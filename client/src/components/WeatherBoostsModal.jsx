import { WEATHER } from '../lib/weather'
import { btn } from '../lib/styles'
import Modal from './Modal'
import TypeBadge from './TypeBadge'
import WeatherIcon from './WeatherIcon'

// The pop-up opened by the "Boosts" button in the header: a quick reference of which Pokémon types
// each weather condition boosts. It reads the table in lib/weather.js (the same one the expedition
// pages use), so there is no second copy of the data to keep in step with the server.
// The Header owns `open`; Close, Escape or a click outside call onClose.
export default function WeatherBoostsModal({ open, onClose }) {
  return (
    <Modal open={open} onClose={onClose} width="34rem">
      <div className="p-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2 className="text-lg font-bold text-slate-900">Weather boosts</h2>
            <p className="mt-1 text-sm text-slate-600">
              Fast and charged moves of these types get a boost in that weather. Weatherdex scores your Pokémon with this chart.
            </p>
          </div>
          <button type="button" className={`${btn.secondary} !px-3 !py-1`} onClick={onClose}>
            Close
          </button>
        </div>

        <ul className="mt-4 divide-y divide-slate-100">
          {Object.entries(WEATHER).map(([condition, info]) => (
            <li key={condition} className="flex flex-col gap-2 py-2.5 sm:flex-row sm:items-center sm:gap-4">
              <div className="flex w-36 shrink-0 items-center gap-2 font-semibold text-slate-800">
                <WeatherIcon condition={condition} className="h-6 w-6 text-slate-600" />
                {info.label}
              </div>
              <div className="flex flex-wrap gap-1.5">
                {info.boosted.map((type) => (
                  <TypeBadge key={type} type={type} />
                ))}
              </div>
            </li>
          ))}
        </ul>
      </div>
    </Modal>
  )
}
