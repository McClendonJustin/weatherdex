import { TYPE_COLORS, TYPE_LIST, cap, inkFor } from '../lib/types'

// A grid of the 18 type buttons for choosing a move type. `value` is the chosen type or null;
// onChange(type) picks one and onChange(null) clears it ("leave unset" is allowed by the API).
export default function TypePicker({ label, value, onChange }) {
  return (
    <fieldset>
      <legend className="mb-2 text-sm font-semibold text-slate-700">{label}</legend>
      <div className="grid grid-cols-3 gap-1.5 sm:grid-cols-6">
        {TYPE_LIST.map((type) => (
          <button
            key={type}
            type="button"
            aria-pressed={value === type}
            onClick={() => onChange(type)}
            className={`rounded-lg px-1 py-2 text-xs font-bold transition focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 ${value === type ? 'ring-4 ring-sky-500 ring-offset-1' : 'opacity-70 hover:opacity-100'}`}
            style={{ background: TYPE_COLORS[type], color: inkFor(TYPE_COLORS[type]) }}
          >
            {cap(type)}
          </button>
        ))}
      </div>
      <button type="button" onClick={() => onChange(null)} className="mt-2 text-xs font-medium text-slate-500 underline">
        {value ? 'Clear (leave unset)' : 'Currently unset'}
      </button>
    </fieldset>
  )
}
