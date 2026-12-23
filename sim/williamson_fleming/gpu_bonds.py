"""Cell and edge bond kernels for TrapGPU. CPU reference and units in neighbour_bonds.py."""

BOND_CL = r"""
#if REAL_IS_F64
typedef double3 bond_vec;
typedef double4 bond_site;
#else
typedef float3 bond_vec;
typedef float4 bond_site;
#endif

static inline real native_link(bond_vec a, bond_vec b, bond_vec wa, bond_vec wb) {
    bond_vec delta = a-b;
    return dot(wa*wb, delta*delta);
}

// The direct spring force is applied here. Its activation derivative must
// also go through the self-adjoint edge mixing in trap_half_bv. Add it to
// the softening factors before that kernel, which recombines them as M F/3.
__kernel void native_bond_kick(
    __global const real *px, __global const real *py, __global const real *pz,
    __global real *vx, __global real *vy, __global real *vz,
    __global real *fx, __global real *fy, __global real *fz,
    __global const bond_site *weights, const int n, const real factor, const real scale
) {
    int q = get_global_id(0), n2 = n*n;
    if (q >= n2*n) return;
    int i = q/n2, j = (q/n)%n, k = q%n;
    int neighbours[6] = {q+(wrap_inc(i,n)-i)*n2, q+(wrap_dec(i,n)-i)*n2,
                         q+(wrap_inc(j,n)-j)*n, q+(wrap_dec(j,n)-j)*n,
                         q+wrap_inc(k,n)-k, q+wrap_dec(k,n)-k};
    bond_vec a = (bond_vec)(px[q],py[q],pz[q]), w = weights[q].xyz;
    bond_vec direct = (bond_vec)(0), derivative = (bond_vec)(0);
    for (int d=0; d<6; ++d) {
        int o = neighbours[d];
        bond_vec delta = a-(bond_vec)(px[o],py[o],pz[o]);
        bond_vec term = weights[o].xyz * delta;
        direct += term;
        derivative += term*delta;
    }
    direct *= scale*w;
    derivative *= factor*(REAL_C(1.0)-w)*(REAL_C(1.0)-w);
    vx[q] -= direct.x; vy[q] -= direct.y; vz[q] -= direct.z;
    fx[q] += derivative.x; fy[q] += derivative.y; fz[q] += derivative.z;
}

// The fourth component caches |Cp|. All offsets use the periodic Yee grid.
__kernel void bond_centres(
    __global const real *px, __global const real *py, __global const real *pz,
    __global bond_site *sites, const int n
) {
    int q = get_global_id(0), n2 = n*n;
    if (q >= n2*n) return;
    int i = q/n2, j = (q/n)%n, k = q%n;
    int x = (wrap_inc(i,n)-i)*n2, y = (wrap_inc(j,n)-j)*n, z = wrap_inc(k,n)-k;
    bond_vec a = REAL_C(0.25) * (bond_vec)(
        px[q]+px[q+y]+px[q+z]+px[q+y+z],
        py[q]+py[q+x]+py[q+z]+py[q+x+z],
        pz[q]+pz[q+x]+pz[q+y]+pz[q+x+y]);
    sites[q] = (bond_site)(a, sqrt(dot(a,a)));
}

static inline real bond_phi(bond_site a, bond_site b, int law) {
    if (law == 3) return REAL_C(2.0)*fmax(REAL_C(0.0), a.w*b.w-dot(a.xyz,b.xyz));
    bond_vec d = a.xyz-b.xyz;
    return dot(d,d);
}

static inline real bond_weight(bond_site a) {
    real aa = dot(a.xyz,a.xyz);
    return aa/(REAL_C(1.0)+aa);
}

static inline real bond_cost(bond_site a, bond_site b, int law, real penalty) {
    real phi = bond_phi(a,b,law);
    real cost = law == 1 ? phi : bond_weight(a)*bond_weight(b)*phi;
    return cost - penalty*dot(a.xyz-b.xyz,a.xyz-b.xyz);
}

static inline bond_vec half_gradient(bond_site a, bond_site b, int law) {
    if (law == 1) return a.xyz-b.xyz;
    real aa = dot(a.xyz,a.xyz);
    real ia = REAL_C(1.0)/(REAL_C(1.0)+aa), wa = aa*ia;
    bond_vec da = law == 3 ? (a.w*b.w*ia)*a.xyz-wa*b.xyz : wa*(a.xyz-b.xyz);
    return bond_weight(b)*(da + (ia*ia*bond_phi(a,b,law))*a.xyz);
}

__kernel void bond_gradient(
    __global const bond_site *sites, __global bond_site *gradient,
    const int n, const int law, const real penalty
) {
    int q = get_global_id(0), n2 = n*n;
    if (q >= n2*n) return;
    int i = q/n2, j = (q/n)%n, k = q%n;
    bond_site a = sites[q];
    bond_vec f =
        half_gradient(a,sites[q+(wrap_inc(i,n)-i)*n2],law) +
        half_gradient(a,sites[q+(wrap_dec(i,n)-i)*n2],law) +
        half_gradient(a,sites[q+(wrap_inc(j,n)-j)*n],law) +
        half_gradient(a,sites[q+(wrap_dec(j,n)-j)*n],law) +
        half_gradient(a,sites[q+wrap_inc(k,n)-k],law) +
        half_gradient(a,sites[q+wrap_dec(k,n)-k],law);
    if (penalty > 0) {
        f += penalty*(
            sites[q+(wrap_inc(i,n)-i)*n2].xyz + sites[q+(wrap_dec(i,n)-i)*n2].xyz +
            sites[q+(wrap_inc(j,n)-j)*n].xyz + sites[q+(wrap_dec(j,n)-j)*n].xyz +
            sites[q+wrap_inc(k,n)-k].xyz + sites[q+wrap_dec(k,n)-k].xyz - REAL_C(6.0)*a.xyz);
    }
    gradient[q] = (bond_site)(f,REAL_C(0.0));
}

// Transpose the interpolation before kicking the three edge velocities.
__kernel void bond_kick(
    __global real *vx, __global real *vy, __global real *vz,
    __global const bond_site *f, const int n, const real scale
) {
    int q = get_global_id(0), n2 = n*n;
    if (q >= n2*n) return;
    int i = q/n2, j = (q/n)%n, k = q%n;
    int x = (wrap_dec(i,n)-i)*n2, y = (wrap_dec(j,n)-j)*n, z = wrap_dec(k,n)-k;
    vx[q] += scale*(f[q].x+f[q+y].x+f[q+z].x+f[q+y+z].x);
    vy[q] += scale*(f[q].y+f[q+x].y+f[q+z].y+f[q+x+z].y);
    vz[q] += scale*(f[q].z+f[q+x].z+f[q+y].z+f[q+x+y].z);
}
"""
