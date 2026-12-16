"""Phase 1 numerical core for the Williamson-Fleming double-loop investigation.

Implements:
- Reference toroidal geometry, (Lk, Tw, Wr) invariants, and Rañada (2,1) knotted fields
- Blind closure and conservation detector with dark-mode separation
- 1D linear/circular Yee-Lorentz solver (s=1, explicit s<1, exact s=0 elliptic) + handover rules + Floquet checks
- 2D cylindrical (r, z) Yee-Lorentz solver by cylindrical mode m + linear B17 vacuum comparison
"""
