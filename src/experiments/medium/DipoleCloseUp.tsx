import type { PickedDipole } from '../../rendering/FieldRenderer';
import { palette } from '../../ui/palette';
import { lifecycleEnvelope } from '../../model/pairMotion';
import { WAVELENGTH_AT_F0 } from '../../model/types';

/**
 * The selected dipole enlarged (Medium's split pane): its two lobes about the fixed centre at the current separation,
 * and how far through its lifetime it is. Geometry is schematic; separation is drawn relative to the pair's own peak.
 */
export function DipoleCloseUp({ picked }: { picked: PickedDipole | null }) {
  if (!picked) return <p className="split-empty">Select a dipole (click the field, or Select first in the Selection tab) to see it here.</p>;
  // Drawn against the pair's own peak; with the separation control at zero the lobes coincide, as in the field.
  const life = Math.min(1, picked.age / picked.lifetime), half = picked.separation > 0 ? lifecycleEnvelope(life, 1) * 61 : 0;
  // Look along this pair’s spin axis and measure its turn from its own birth orientation.
  const dx = half * Math.cos(Math.PI * life), dy = -half * Math.sin(Math.PI * life);
  // c/f in L₀ (c = 299 792 458 m/s, f₀ = 10²⁰ Hz, L₀ = 10⁻¹³ m): the wavelength the pair opens to before reduction.
  const wavelength = WAVELENGTH_AT_F0 / picked.frequency;
  return (
    <figure className="dipole-close-up" aria-label={`Dipole ${picked.slot}:${picked.generation} close-up`}>
      <svg viewBox="0 0 320 200" role="img" aria-label={`Lobes ${picked.separation.toFixed(3)} L₀ apart about a fixed centre, ${Math.round(life * 100)} percent of the lifetime elapsed, turned ${Math.round(life * 180)} degrees from birth`}>
        <circle cx="160" cy="89" r="82" fill="none" stroke={palette.line2} strokeDasharray="3 6"/>
        <line x1={160 - dx} y1={89 - dy} x2={160 + dx} y2={89 + dy} stroke={palette.text3}/>
        <circle cx="160" cy="89" r="3" fill={palette.dataMark}/>
        {([-1, 1] as const).map(sign => <g key={sign} transform={`translate(${160 + sign * dx} ${89 + sign * dy})`}>
          <circle r="17" fill={sign > 0 ? palette.dataPosLo : palette.dataNegLo} stroke={sign > 0 ? palette.dataPos : palette.dataNeg}/>
          {half >= 15 && <text y="6" textAnchor="middle" fill={palette.text}>{sign > 0 ? '+' : '−'}</text>}
        </g>)}
        <text x="160" y="190" textAnchor="middle" fill={palette.text3} fontSize="11">Along spin axis · {Math.round(life * 180)}° from birth · relative scale</text>
      </svg>
      <figcaption>
        <strong>Dipole {picked.slot}:{picked.generation}</strong>
        <span>{picked.frequency.toFixed(3)} f₀ · wavelength c/f = {wavelength.toFixed(1)} L₀ · drawn separation {picked.separation.toFixed(4)} L₀ · {Math.round(life * 100)}% of lifetime</span>
        <div className="life-track"><i style={{ width: `${life * 100}%` }}/></div>
      </figcaption>
    </figure>
  );
}
