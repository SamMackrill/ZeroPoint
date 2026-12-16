"""Zero-dependency OpenCL GPU runtime (via ctypes) for Williamson-Fleming 3D solvers.

Automatically discovers the fastest OpenCL GPU on the system (e.g., AMD Radeon RX 7900 GRE),
supports both float32 and float64 (when cl_khr_fp64 is available), caches compiled kernels
in-process, and falls back cleanly to CPU when no OpenCL GPU is available or WF_DEVICE=cpu.

Environment variables:
    WF_DEVICE=auto|gpu|cpu   Device selection (default: auto)
"""
from __future__ import annotations

import ctypes
import os
import sys
import threading
from typing import Any

import numpy as np

# OpenCL constants
CL_SUCCESS = 0
CL_DEVICE_TYPE_GPU = 1 << 2
CL_PLATFORM_NAME = 0x0902
CL_DEVICE_MAX_COMPUTE_UNITS = 0x1002
CL_DEVICE_GLOBAL_MEM_SIZE = 0x1010
CL_DEVICE_NAME = 0x102B
CL_DEVICE_DOUBLE_FP_CONFIG = 0x1032
CL_DEVICE_BOARD_NAME_AMD = 0x4038

CL_MEM_READ_WRITE = 1 << 0
CL_MEM_WRITE_ONLY = 1 << 1
CL_MEM_READ_ONLY = 1 << 2
CL_MEM_COPY_HOST_PTR = 1 << 5

CL_PROGRAM_BUILD_LOG = 0x1183
CL_TRUE = 1
CL_FALSE = 0


def _load_opencl_lib() -> ctypes.CDLL | None:
    candidates: list[str]
    if sys.platform == "win32":
        candidates = ["OpenCL.dll"]
    elif sys.platform == "darwin":
        candidates = ["/System/Library/Frameworks/OpenCL.framework/OpenCL"]
    else:
        candidates = ["libOpenCL.so.1", "libOpenCL.so"]
    loader = ctypes.WinDLL if sys.platform == "win32" else ctypes.CDLL
    for name in candidates:
        try:
            lib = loader(name)
            _configure_prototypes(lib)
            return lib
        except OSError:
            continue
    return None


def _configure_prototypes(cl: Any) -> None:
    vp = ctypes.c_void_p
    u32 = ctypes.c_uint32
    u64 = ctypes.c_uint64
    i32 = ctypes.c_int32
    sz = ctypes.c_size_t
    p = ctypes.POINTER

    cl.clGetPlatformIDs.argtypes = [u32, vp, vp]
    cl.clGetPlatformIDs.restype = i32
    cl.clGetPlatformInfo.argtypes = [vp, u32, sz, vp, vp]
    cl.clGetPlatformInfo.restype = i32
    cl.clGetDeviceIDs.argtypes = [vp, u64, u32, vp, vp]
    cl.clGetDeviceIDs.restype = i32
    cl.clGetDeviceInfo.argtypes = [vp, u32, sz, vp, vp]
    cl.clGetDeviceInfo.restype = i32

    cl.clCreateContext.argtypes = [vp, u32, vp, vp, vp, vp]
    cl.clCreateContext.restype = vp
    cl.clReleaseContext.argtypes = [vp]
    cl.clReleaseContext.restype = i32

    cl.clCreateCommandQueue.argtypes = [vp, vp, u64, vp]
    cl.clCreateCommandQueue.restype = vp
    cl.clReleaseCommandQueue.argtypes = [vp]
    cl.clReleaseCommandQueue.restype = i32
    cl.clFinish.argtypes = [vp]
    cl.clFinish.restype = i32
    cl.clFlush.argtypes = [vp]
    cl.clFlush.restype = i32

    cl.clCreateBuffer.argtypes = [vp, u64, sz, vp, vp]
    cl.clCreateBuffer.restype = vp
    cl.clReleaseMemObject.argtypes = [vp]
    cl.clReleaseMemObject.restype = i32

    cl.clEnqueueReadBuffer.argtypes = [vp, vp, u32, sz, sz, vp, u32, vp, vp]
    cl.clEnqueueReadBuffer.restype = i32
    cl.clEnqueueWriteBuffer.argtypes = [vp, vp, u32, sz, sz, vp, u32, vp, vp]
    cl.clEnqueueWriteBuffer.restype = i32
    cl.clEnqueueCopyBuffer.argtypes = [vp, vp, vp, sz, sz, sz, u32, vp, vp]
    cl.clEnqueueCopyBuffer.restype = i32

    cl.clCreateProgramWithSource.argtypes = [vp, u32, p(ctypes.c_char_p), p(sz), vp]
    cl.clCreateProgramWithSource.restype = vp
    cl.clBuildProgram.argtypes = [vp, u32, vp, ctypes.c_char_p, vp, vp]
    cl.clBuildProgram.restype = i32
    cl.clGetProgramBuildInfo.argtypes = [vp, vp, u32, sz, vp, vp]
    cl.clGetProgramBuildInfo.restype = i32
    cl.clReleaseProgram.argtypes = [vp]
    cl.clReleaseProgram.restype = i32

    cl.clCreateKernel.argtypes = [vp, ctypes.c_char_p, vp]
    cl.clCreateKernel.restype = vp
    cl.clReleaseKernel.argtypes = [vp]
    cl.clReleaseKernel.restype = i32
    cl.clSetKernelArg.argtypes = [vp, u32, sz, vp]
    cl.clSetKernelArg.restype = i32
    cl.clEnqueueNDRangeKernel.argtypes = [vp, vp, u32, vp, vp, vp, u32, vp, vp]
    cl.clEnqueueNDRangeKernel.restype = i32


def _check(err: int, msg: str = "OpenCL error") -> None:
    if err != CL_SUCCESS:
        raise RuntimeError(f"{msg}: cl_int={err}")


class CLBuffer:
    """RAII wrapper around a cl_mem device buffer."""

    __slots__ = ("_cl", "_mem", "nbytes", "_ptr_box")

    def __init__(self, cl: Any, mem: int, nbytes: int) -> None:
        self._cl = cl
        self._mem = mem
        self.nbytes = nbytes
        self._ptr_box = ctypes.c_void_p(mem)

    def __del__(self) -> None:
        mem = getattr(self, "_mem", None)
        if mem:
            self._mem = 0
            try:
                self._cl.clReleaseMemObject(mem)
            except Exception:
                pass

    def write(self, queue: int, arr: np.ndarray, blocking: bool = False) -> None:
        a = np.ascontiguousarray(arr)
        err = self._cl.clEnqueueWriteBuffer(
            queue, self._mem, CL_TRUE if blocking else CL_FALSE,
            0, a.nbytes, ctypes.c_void_p(a.ctypes.data), 0, None, None,
        )
        _check(err, "clEnqueueWriteBuffer")

    def read(self, queue: int, out: np.ndarray, nbytes: int | None = None, blocking: bool = True) -> np.ndarray:
        nb = out.nbytes if nbytes is None else nbytes
        err = self._cl.clEnqueueReadBuffer(
            queue, self._mem, CL_TRUE if blocking else CL_FALSE,
            0, nb, ctypes.c_void_p(out.ctypes.data), 0, None, None,
        )
        _check(err, "clEnqueueReadBuffer")
        return out

    def copy_to(self, queue: int, dst: CLBuffer, nbytes: int | None = None) -> None:
        nb = self.nbytes if nbytes is None else nbytes
        err = self._cl.clEnqueueCopyBuffer(
            queue, self._mem, dst._mem, 0, 0, nb, 0, None, None,
        )
        _check(err, "clEnqueueCopyBuffer")


class CLKernel:
    """RAII wrapper around a cl_kernel handle with fast typed argument binding."""

    __slots__ = ("_cl", "_kernel")

    def __init__(self, cl: Any, kernel: int) -> None:
        self._cl = cl
        self._kernel = kernel

    def __del__(self) -> None:
        k = getattr(self, "_kernel", None)
        if k:
            self._kernel = 0
            try:
                self._cl.clReleaseKernel(k)
            except Exception:
                pass

    def set_buf(self, idx: int, buf: CLBuffer) -> None:
        _check(
            self._cl.clSetKernelArg(self._kernel, idx, ctypes.sizeof(ctypes.c_void_p), ctypes.byref(buf._ptr_box)),
            f"clSetKernelArg(buf {idx})",
        )

    def set_i32(self, idx: int, val: int) -> None:
        v = ctypes.c_int32(val)
        _check(self._cl.clSetKernelArg(self._kernel, idx, 4, ctypes.byref(v)), f"clSetKernelArg(i32 {idx})")

    def set_u64(self, idx: int, val: int) -> None:
        v = ctypes.c_uint64(val)
        _check(self._cl.clSetKernelArg(self._kernel, idx, 8, ctypes.byref(v)), f"clSetKernelArg(u64 {idx})")

    def set_f32(self, idx: int, val: float) -> None:
        v = ctypes.c_float(val)
        _check(self._cl.clSetKernelArg(self._kernel, idx, 4, ctypes.byref(v)), f"clSetKernelArg(f32 {idx})")

    def set_f64(self, idx: int, val: float) -> None:
        v = ctypes.c_double(val)
        _check(self._cl.clSetKernelArg(self._kernel, idx, 8, ctypes.byref(v)), f"clSetKernelArg(f64 {idx})")

    def set_real(self, idx: int, val: float, is_f64: bool) -> None:
        if is_f64:
            self.set_f64(idx, val)
        else:
            self.set_f32(idx, val)

    def launch_1d(self, queue: int, n_items: int, local_size: int = 256) -> None:
        g = ((n_items + local_size - 1) // local_size) * local_size
        gsz = ctypes.c_size_t(g)
        lsz = ctypes.c_size_t(local_size)
        _check(
            self._cl.clEnqueueNDRangeKernel(
                queue, self._kernel, 1, None, ctypes.byref(gsz), ctypes.byref(lsz), 0, None, None
            ),
            "clEnqueueNDRangeKernel",
        )


class GPUContext:
    """Process-wide OpenCL GPU context with compiled program cache and thread-local queues."""

    def __init__(self, cl: Any, device: int, name: str, compute_units: int, vram_bytes: int, has_fp64: bool) -> None:
        self.cl = cl
        self.device = device
        self.name = name
        self.compute_units = compute_units
        self.vram_bytes = vram_bytes
        self.has_fp64 = has_fp64
        err = ctypes.c_int32(0)
        dev_box = ctypes.c_void_p(device)
        self.ctx = cl.clCreateContext(None, 1, ctypes.byref(dev_box), None, None, ctypes.byref(err))
        _check(err.value, "clCreateContext")
        self._prog_lock = threading.Lock()
        self._programs: dict[tuple[str, str], int] = {}
        self._tls = threading.local()

    def queue(self) -> int:
        q = getattr(self._tls, "queue", None)
        if q is None:
            err = ctypes.c_int32(0)
            q = self.cl.clCreateCommandQueue(self.ctx, self.device, 0, ctypes.byref(err))
            _check(err.value, "clCreateCommandQueue")
            self._tls.queue = q
        return q

    def finish(self, queue: int | None = None) -> None:
        _check(self.cl.clFinish(self.queue() if queue is None else queue), "clFinish")

    def empty(self, nbytes: int, flags: int = CL_MEM_READ_WRITE) -> CLBuffer:
        err = ctypes.c_int32(0)
        mem = self.cl.clCreateBuffer(self.ctx, flags, max(nbytes, 4), None, ctypes.byref(err))
        _check(err.value, "clCreateBuffer")
        return CLBuffer(self.cl, mem, max(nbytes, 4))

    def from_numpy(self, arr: np.ndarray, flags: int = CL_MEM_READ_WRITE) -> CLBuffer:
        a = np.ascontiguousarray(arr)
        err = ctypes.c_int32(0)
        mem = self.cl.clCreateBuffer(
            self.ctx, flags | CL_MEM_COPY_HOST_PTR, max(a.nbytes, 4),
            ctypes.c_void_p(a.ctypes.data) if a.nbytes > 0 else None, ctypes.byref(err),
        )
        _check(err.value, "clCreateBuffer(COPY_HOST_PTR)")
        return CLBuffer(self.cl, mem, max(a.nbytes, 4))

    def get_program(self, key: str, source: str, dtype: str, extra_opts: str = "") -> int:
        if dtype == "float64" and not self.has_fp64:
            raise RuntimeError(f"OpenCL device {self.name} does not support float64")
        cache_key = (key, dtype)
        prog = self._programs.get(cache_key)
        if prog is not None:
            return prog
        with self._prog_lock:
            prog = self._programs.get(cache_key)
            if prog is not None:
                return prog
            header = (
                "#pragma OPENCL EXTENSION cl_khr_fp64 : enable\n"
                "typedef double real;\n"
                "#define REAL_C(x) (x)\n"
                "#define REAL_IS_F64 1\n"
                if dtype == "float64"
                else (
                    "#pragma OPENCL EXTENSION cl_khr_fp64 : enable\n"
                    "typedef float real;\n"
                    "#define REAL_C(x) (x##f)\n"
                    "#define REAL_IS_F64 0\n"
                )
            )
            if dtype == "float32" and not self.has_fp64:
                header = "typedef float real;\n#define REAL_C(x) (x##f)\n#define REAL_IS_F64 0\n#define NO_FP64_ACCUM 1\n"
            full_src = (header + source).encode("utf-8")
            c_src = ctypes.c_char_p(full_src)
            c_len = ctypes.c_size_t(len(full_src))
            err = ctypes.c_int32(0)
            prog = self.cl.clCreateProgramWithSource(
                self.ctx, 1, ctypes.byref(c_src), ctypes.byref(c_len), ctypes.byref(err)
            )
            _check(err.value, f"clCreateProgramWithSource({key})")
            dev_box = ctypes.c_void_p(self.device)
            opts = extra_opts.encode("utf-8")
            berr = self.cl.clBuildProgram(prog, 1, ctypes.byref(dev_box), opts, None, None)
            if berr != CL_SUCCESS:
                log_sz = ctypes.c_size_t(0)
                self.cl.clGetProgramBuildInfo(prog, self.device, CL_PROGRAM_BUILD_LOG, 0, None, ctypes.byref(log_sz))
                buf = ctypes.create_string_buffer(log_sz.value + 1)
                self.cl.clGetProgramBuildInfo(prog, self.device, CL_PROGRAM_BUILD_LOG, log_sz.value, buf, None)
                self.cl.clReleaseProgram(prog)
                raise RuntimeError(f"OpenCL build failed for {key} ({dtype}):\n{buf.value.decode('utf-8', 'replace')}")
            self._programs[cache_key] = prog
            return prog

    def kernel(self, prog: int, name: str) -> CLKernel:
        err = ctypes.c_int32(0)
        k = self.cl.clCreateKernel(prog, name.encode("utf-8"), ctypes.byref(err))
        _check(err.value, f"clCreateKernel({name})")
        return CLKernel(self.cl, k)


_CTX_LOCK = threading.Lock()
_CTX_INITIALIZED = False
_CTX_INSTANCE: GPUContext | None = None


def _probe_best_gpu() -> GPUContext | None:
    cl = _load_opencl_lib()
    if cl is None:
        return None
    n_plat = ctypes.c_uint32(0)
    if cl.clGetPlatformIDs(0, None, ctypes.byref(n_plat)) != CL_SUCCESS or n_plat.value == 0:
        return None
    plats = (ctypes.c_void_p * n_plat.value)()
    if cl.clGetPlatformIDs(n_plat.value, plats, None) != CL_SUCCESS:
        return None

    best: tuple[int, int, int, str, bool] | None = None
    buf = ctypes.create_string_buffer(256)
    for p in plats:
        n_dev = ctypes.c_uint32(0)
        if cl.clGetDeviceIDs(p, CL_DEVICE_TYPE_GPU, 0, None, ctypes.byref(n_dev)) != CL_SUCCESS or n_dev.value == 0:
            continue
        devs = (ctypes.c_void_p * n_dev.value)()
        if cl.clGetDeviceIDs(p, CL_DEVICE_TYPE_GPU, n_dev.value, devs, None) != CL_SUCCESS:
            continue
        for d in devs:
            cu = ctypes.c_uint32(0)
            mem = ctypes.c_uint64(0)
            fp64 = ctypes.c_uint64(0)
            cl.clGetDeviceInfo(d, CL_DEVICE_MAX_COMPUTE_UNITS, 4, ctypes.byref(cu), None)
            cl.clGetDeviceInfo(d, CL_DEVICE_GLOBAL_MEM_SIZE, 8, ctypes.byref(mem), None)
            cl.clGetDeviceInfo(d, CL_DEVICE_DOUBLE_FP_CONFIG, 8, ctypes.byref(fp64), None)
            name = ""
            if cl.clGetDeviceInfo(d, CL_DEVICE_BOARD_NAME_AMD, 256, buf, None) == CL_SUCCESS and buf.value:
                name = buf.value.decode("utf-8", "replace").strip()
            if not name and cl.clGetDeviceInfo(d, CL_DEVICE_NAME, 256, buf, None) == CL_SUCCESS:
                name = buf.value.decode("utf-8", "replace").strip()
            cand = (int(cu.value), int(mem.value), int(d), name, bool(fp64.value))
            if best is None or (cand[0], cand[1]) > (best[0], best[1]):
                best = cand

    if best is None:
        return None
    cu_val, mem_val, dev_id, name, has_fp64 = best
    return GPUContext(cl, dev_id, name, cu_val, mem_val, has_fp64)


def get_gpu_context(dtype: str = "float32") -> GPUContext | None:
    """Return the active OpenCL GPUContext if enabled and compatible with `dtype`, else None."""
    mode = os.environ.get("WF_DEVICE", "auto").strip().lower()
    if mode == "cpu":
        return None
    global _CTX_INITIALIZED, _CTX_INSTANCE
    if not _CTX_INITIALIZED:
        with _CTX_LOCK:
            if not _CTX_INITIALIZED:
                try:
                    _CTX_INSTANCE = _probe_best_gpu()
                except Exception:
                    _CTX_INSTANCE = None
                _CTX_INITIALIZED = True
    ctx = _CTX_INSTANCE
    if ctx is None:
        if mode == "gpu":
            raise RuntimeError("WF_DEVICE=gpu was requested, but no usable OpenCL GPU was found")
        return None
    if dtype == "float64" and not ctx.has_fp64:
        if mode == "gpu":
            raise RuntimeError(f"WF_DEVICE=gpu was requested for float64, but {ctx.name} lacks FP64")
        return None
    return ctx


def gpu_available(dtype: str = "float32") -> bool:
    """Return True if an OpenCL GPU backend is active for the requested dtype."""
    return get_gpu_context(dtype) is not None


def recommended_workers(cpu_default: int, gpu_workers: int = 2) -> int:
    """Default worker count: fewer workers when GPU-accelerated to keep queues saturated with low overhead."""
    return gpu_workers if gpu_available("float32") else cpu_default


# Common OpenCL C helper snippet for indexing, Yee stencils, and fast stateless PRNG.
COMMON_CL_HEADER = r"""
#ifdef NO_FP64_ACCUM
typedef float acc_t;
#else
typedef double acc_t;
#endif

static inline int wrap_inc(int i, int n) { return (i + 1 == n) ? 0 : (i + 1); }
static inline int wrap_dec(int i, int n) { return (i == 0) ? (n - 1) : (i - 1); }
static inline int idx3(int i, int j, int k, int n) { return (i * n + j) * n + k; }

// Stateless SplitMix64 counter PRNG -> uniform double in [0, 1)
static inline ulong splitmix64(ulong x) {
    x += 0x9e3779b97f4a7c15UL;
    x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9UL;
    x = (x ^ (x >> 27)) * 0x94d049bb133111ebUL;
    return x ^ (x >> 31);
}

static inline real rand_u01(ulong seed, ulong counter) {
    ulong r = splitmix64(seed ^ (counter * 0x9e3779b97f4a7c15UL));
#if REAL_IS_F64
    return (double)(r >> 11) * (1.0 / 9007199254740992.0);
#else
    return (float)(r >> 40) * (1.0f / 16777216.0f);
#endif
}

static inline real softening_F(real y2, real zeta, real inv_ps2) {
    return (REAL_C(1.0) - zeta) + zeta / (REAL_C(1.0) + y2 * inv_ps2);
}

static inline real potential_V(real y2, real w02_over_2g, real zeta, real ps2, real inv_ps2) {
    if (zeta == REAL_C(0.0)) return w02_over_2g * y2;
    return w02_over_2g * ((REAL_C(1.0) - zeta) * y2 + zeta * ps2 * log1p(y2 * inv_ps2));
}
"""
