"""Independent checks of the Phase 2 conclusion (14 December 2026).

Run from the repository root: python -m sim.williamson_fleming.review_phase2_checks
Takes about ten minutes. Units: lambda_0 = T_0 = c = eps0 = mu0 = 1.

1. detector_check  Can the detector report a loop that forms after release?
2. seed_check      Are the Test B seeds double loops, and are they resolved?
3. trap_check      Does any medium in this family keep energy in place?
4. renewal_check   Does that survive pair replacement?
"""
import inspect, math, time
import numpy as np
import torch
import sim.williamson_fleming.solver_3d as M
from sim.williamson_fleming.detector import FieldSnapshot, analyse_field_history, scan_field_history
from sim.williamson_fleming.solver_3d import (
    Sim3DConfig, _yee_curl_E as cE, _yee_curl_B as cB, _edge_p2_components as P2, _edge_mix_avg as mix,
    _softening_F_1d as Ff, _potential_V_1d as Vf, _edges_to_centres as e2c, _faces_to_centres as f2c)

torch.set_num_threads(8)
TAU = 2 * math.pi
cap = {}


def spy(sn, co, U0=None, **k):
    """Keep the snapshots and skip the detector."""
    cap.update(sn=sn, co=co, U0=U0)
    return dict(classification='-')


def detector_check():
    # C1: perfect double loop that FORMS from a diffuse pulse (ground truth: double loop from t=1 on)
    def formed(t_form, t_end, loss=0.0, n=24, steps=61):
        g=(np.arange(n)+.5)/n*1.2-.6; X,Y,Z=np.meshgrid(g,g,g,indexing='ij'); rho=np.hypot(X,Y); s_=np.where(rho>1e-12,rho,1)
        rh=np.stack([X/s_,Y/s_,0*X],-1); ph=np.stack([-Y/s_,X/s_,0*X],-1); zh=np.zeros_like(rh); zh[...,2]=1
        ring=np.exp(-((rho-.2)**2+Z**2)/(2*.09**2)); blob=np.exp(-(X**2+Y**2+Z**2)/(2*.2**2))
        blob*=math.sqrt((ring**2).sum()/(blob**2).sum()/(1-loss))
        out=[]
        for t in np.linspace(0,t_end,steps):
            a=min(1,t/t_form) if t_form>0 else 1.; c,s=math.cos(TAU*t),math.sin(TAU*t)
            E=a*ring[...,None]*(c*rh+s*zh); B=a*ring[...,None]*(-s*rh+c*zh)
            q=math.sqrt(1-a*a); E=E+q*blob[...,None]*np.array([1.,0,0]); B=B+q*blob[...,None]*np.array([0,1.,0])
            u=a*a*ring**2+q*q*blob**2; S=(2*TAU*rho*a*a*ring**2)[...,None]*ph
            out.append(FieldSnapshot(t=float(t),E=E,B=B,u_em=u,u_total=u,u_dark=0*u,S=S))
        return out,(g,g,g)
    for name,(tf,te,l) in {'already a loop at t=0':(0,4,0),'forms by t=1, no loss':(1,4,0),'forms by t=1, sheds 30%':(1,4,.3),'forms by t=0.5, then 9.5 clean periods':(.5,10,.3)}.items():
        sn,c=formed(tf,te,l); r=analyse_field_history(sn,c); print(f"{name:42s}->",r['classification'],{k:round(r[k],3) if isinstance(r[k],float) else r[k] for k in ('f_keep_min','radius_drift','T_hat','N_phi_flux','D_full')})
        if tf:
            # The scanner must find the late loop by itself, from the whole history.
            r=scan_field_history(sn,c); print('   scanner on the whole history ->',r['classification'],'from t =',round(r.get('t_start',float('nan')),2))
            late=[q for q in sn if q.t>=tf]; r=analyse_field_history(late,c); print('   control: trimmed by hand after formation ->',r['classification'])


def seed_check():
    def go(tag,n,T=1.0,L=1.2,wa=.25,snaps=6,**k):
        t0=time.time(); cfg=Sim3DConfig(experiment='test_b_torus',n=n,box_length=L,absorber_width=wa,periods=T,n_snapshots=snaps,dtype='float32',groups=k.pop('groups',1),**k)
        r=M.run_3d_simulation(cfg); x=cap['co'][0]; h=x[1]-x[0]; X,Y,Z=np.meshgrid(x,x,x,indexing='ij'); rho=np.maximum(np.hypot(X,Y),.5*h); R=np.sqrt(X*X+Y*Y+Z*Z); out=[]
        for sn in cap['sn']:
            Sp=(-Y*sn.S[...,0]+X*sn.S[...,1])/rho; u=sn.u_total.sum()*h**3; c=R<.25
            out.append(f"t{sn.t:.2f} core {sn.u_total[c].sum()*h**3/cap['U0']:.3f} turns/T0 {(Sp/rho)[c].sum()*h**3/TAU/(sn.u_total[c].sum()*h**3):+.2f}")
        s=cap['sn'][0]; bound=(s.u_total/rho).sum()/s.u_total.sum()/TAU
        f=sum(abs(np.fft.fftn(s.B[...,i]))**2 for i in range(3)); q=np.fft.fftfreq(n,h); K=np.sqrt(q[:,None,None]**2+q[None,:,None]**2+q[None,None,:]**2)
        print(f"{tag} n{n} h{h:.4f} w/h={r['seed_meta']['w_tube']/h:.2f} r*/h={1/(4*math.pi)/h:.1f} projE {r['seed_meta']['proj_removed_E']} meanK {(f*K).sum()/f.sum():.1f} light-speed ceiling on turns {bound:.2f} [{time.time()-t0:.0f}s]\n    "+' | '.join(out),flush=True)
    go('vac',24,share=1.0,coupling=0.); go('vac',60,share=1.0,coupling=0.); go('vac',120,share=1.0,coupling=0.)
    nl=dict(share=.5,omega0=10*math.pi,zeta=.85,amplitude=3.)
    go('strong',24,**nl); go('strong',60,**nl); go('strong',120,**nl)
    for k in (0,2): go(f'vac k={k}',120,share=1.0,coupling=0.,torus_k=k,T=.3,snaps=6)
    go('vac thin w/b=.3',160,L=.8,wa=.15,share=1.0,coupling=0.,torus_width_ratio=.3,T=.2,snaps=6)


def run(zeta,A,s=.2,f0=.7,d=.32,L=2.4,n=48,T=12,wa=.45,spin=1,fseed=1.0,dtype=torch.float32,verbose=True):
    h=L/n; ih=1/h; w0=TAU*f0; g=w0**2*(1-s); Ps=1.
    Fm=max(1,1-zeta); dt=min(.3*h*math.sqrt(s)/math.sqrt(3),.09/math.sqrt(w0**2*Fm+g/s))
    xv=-L/2+np.arange(n)*h; xc=xv+h/2
    def faces(fn): return [torch.tensor(fn(*np.meshgrid(*c,indexing='ij'))[i],dtype=dtype) for i,c in enumerate(((xv,xc,xc),(xc,xv,xc),(xc,xc,xv)))]
    def bump(X,Y,Z): return np.exp(-(X*X+Y*Y+Z*Z)/(2*(d/2)**2))
    Ax=cB(*faces(lambda X,Y,Z:(bump(X,Y,Z),0*X,0*X)),ih); Ay=cB(*faces(lambda X,Y,Z:(0*X,bump(X,Y,Z),0*X)),ih)
    pk=float(torch.sqrt(sum(a*a for a in Ax)).max()); 
    p=[A*a/pk for a in Ax]; v=[spin*TAU*fseed*A*a/pk for a in Ay]
    D=[a.clone() for a in p]; B=[torch.zeros_like(a) for a in p]
    def sig(a,b,c):
        q=[np.maximum(abs(x)-(L/2-wa),0)/wa for x in (a,b,c)]
        return torch.tensor(20*(q[0][:,None,None]**3+q[1][None,:,None]**3+q[2][None,None,:]**3),dtype=dtype)
    de=[torch.exp(-dt*sig(*c)) for c in ((xc,xv,xv),(xv,xc,xv),(xv,xv,xc))]; db=[torch.exp(-dt*sig(*c)) for c in ((xv,xc,xc),(xc,xv,xc),(xc,xc,xv))]
    X,Y,Z=np.meshgrid(xc,xc,xc,indexing='ij'); R=np.sqrt(X*X+Y*Y+Z*Z); rho=np.hypot(X,Y); core=R<.45
    def force(p):
        if zeta==0: return [w0**2*q for q in p]
        F=mix(*[Ff(q,zeta,Ps) for q in P2(*p)]); return [w0**2/3*a*q for a,q in zip(F,p)]
    def diag():
        E=[(a-b)/s for a,b in zip(D,p)]; Ec=e2c(*E).numpy(); Bc=f2c(*B).numpy(); pc=e2c(*p).numpy(); vc=e2c(*v).numpy()
        uem=.5*(s*(Ec**2).sum(-1)+(Bc**2).sum(-1)); V=Vf(torch.tensor((pc**2).sum(-1)),w0,g,zeta,Ps).numpy()
        u=uem+(vc**2).sum(-1)/2/g+V; Sv=np.cross(Ec,Bc); Sp=(-Y*Sv[...,0]+X*Sv[...,1])/rho
        jrot=(np.cross(pc,vc)[...,2]/g)[core].sum()*h**3; jem=(rho*Sp)[core].sum()*h**3
        return u.sum()*h**3,u[core].sum()*h**3,uem[core].sum()*h**3,jrot,jem,(Sp/rho)[core].sum()*h**3/TAU
    U0=diag(); N=int(T/dt); out=[]; pr=[]; i0=n//2
    ix=np.unravel_index(int(torch.sqrt(p[0]**2+p[1]**2).argmax()),p[0].shape)
    for k in range(N+1):
        if k%max(1,N//int(T))==0: q=diag(); out.append((k*dt,*q))
        pr.append((float(p[0][ix]),float(p[1][ix])))
        for half in (0,1):
            E=[(a-b)/s for a,b in zip(D,p)]; c=cE(*E,ih); B=[a-.5*dt*b for a,b in zip(B,c)]
            f=force(p); v=[a+.5*dt*(g*e-q) for a,e,q in zip(v,E,f)]
            if half==0: c=cB(*B,ih); D=[a+dt*b for a,b in zip(D,c)]; p=[a+dt*b for a,b in zip(p,v)]
        D=[a*b for a,b in zip(D,de)]; p=[a*b for a,b in zip(p,de)]; v=[a*b for a,b in zip(v,de)]; B=[a*b for a,b in zip(B,db)]
    pr=np.array(pr); m=len(pr)//2; z=(pr[m:,0]+1j*pr[m:,1])*np.hanning(len(pr)-m); sp=abs(np.fft.fft(z,8*len(z)))**2; fr=np.fft.fftfreq(8*len(z),dt); fpk=fr[sp.argmax()]
    keep={int(round(o[0])):o[2]/U0[0] for o in out}
    print(f"zeta{zeta:+.2f} A{A} s{s} f0={f0} gap {f0:.2f}-{f0/math.sqrt(s):.2f} d{d} n{n}: core energy "+' '.join(f"{t}T:{keep.get(t,float('nan')):.2f}" for t in (0,1,2,4,6,8,10,12,20) if t in keep)+f" | late freq {fpk:+.2f} | EM share of core {out[-1][3]/out[-1][2]:.2f} | Jtot/U*2pi {TAU*(out[-1][4]+out[-1][5])/out[-1][2]:+.2f} turns/T0 {out[-1][6]/out[-1][2]:+.2f}",flush=True)
    return out,fpk


def trap_check():
    run(0, 8., T=20); run(.85, 8., T=20); run(.85, 8., T=20, n=64); run(.85, 8., T=20, n=64, L=3.2)
    run(.85, 8., T=20, f0=5., n=40)  # the dipole frequency used in Phase 2


def renewal_check():
    src=inspect.getsource(M.run_3d_simulation)
    a="    # Optional symmetry controls (Section 5: field reversal and mirror image)\n"; assert src.count(a)==1
    src=src.replace(a,'''    if True:
            _b=lambda X,Y,Z: np.exp(-(X*X+Y*Y+Z*Z)/(2*(.16)**2))
            _Ax=_yee_curl_B(*_init_faces_from_func(lambda X,Y,Z:(_b(X,Y,Z),0*X,0*X)),inv_h); _Ay=_yee_curl_B(*_init_faces_from_func(lambda X,Y,Z:(0*X,_b(X,Y,Z),0*X)),inv_h)
            _k=cfg.amplitude/float(torch.sqrt(sum(q*q for q in _Ax)).max())
            Dx,Dy,Dz=[_k*q for q in _Ax]; Bx,By,Bz=[0*q for q in _Ax]
            px[:],py[:],pz[:]=Dx,Dy,Dz; vx[:],vy[:],vz[:]=[TAU*_k*q for q in _Ay]
    '''+a)
    exec(compile(src,'patched','exec'),M.__dict__)
    M.analyse_field_history=spy
    def go(rule,zeta=.85,A=8.,T=10.,n=36,life=.5,kappa=0.):
        t0=time.time(); cfg=M.Sim3DConfig(experiment='test_a_curl',n=n,share=.2,omega0=TAU*.7,zeta=zeta,amplitude=A,pulse_width=.45,rule=rule,kappa=kappa,groups=1 if rule=='none' else 4,lifetime=life,periods=T,n_snapshots=11,seed=101,dtype='float64')
        r=M.run_3d_simulation(cfg); x=cap['co'][0]; h=x[1]-x[0]; G=np.stack(np.meshgrid(x,x,x,indexing='ij'),-1); m=(G**2).sum(-1)<.45**2
        print(f"{rule:12s} zeta{zeta} life{life} dU{r['delta_U']:.0e} net renewal work {r['W_renew_pos_ratio']+r['W_renew_neg_ratio']:+.2f} core energy "+' '.join(f"{s.t:.0f}:{s.u_total[m].sum()*h**3/cap['U0']:.2f}" for s in cap['sn'])+f" [{time.time()-t0:.0f}s]",flush=True)
    go('none'); go('none',zeta=0.); go('em_induced'); go('r2_conserve'); go('kappa')
    go('em_induced',life=1.9); go('r2_conserve',life=1.9); go('em_induced',life=4.)


if __name__ == '__main__':
    detector_check()
    original = M.analyse_field_history
    M.analyse_field_history = spy
    M.scan_field_history = lambda *a, **k: {}  # added to the solver in Phase 2b; not needed here
    seed_check()
    trap_check()
    renewal_check()
    M.analyse_field_history = original
