// Two small bars showing how many of a Pokémon's move types the weather boosts (0, 1 or 2). Green = boosted.
import { scoreOf } from '../lib/score'

export default function ScoreBars({ fast, charged, boosted }) {
  const score = scoreOf(fast, charged, boosted)
  return (
    <div className="mt-1 flex justify-center gap-0.5" title={`${score} of 2 move types boosted`}>
      {[0, 1].map((i) => (
        <span key={i} className={`h-1.5 w-4 rounded-full ${i < score ? 'bg-emerald-500' : 'bg-slate-200'}`} />
      ))}
    </div>
  )
}
