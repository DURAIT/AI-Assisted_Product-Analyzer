import { PRESETS } from "../scoring";

export default function PriorityBar({ preset, weights, onPreset, onWeights, customOpen, setCustomOpen }) {
  return (
    <div className="card priority">
      <div className="priority-row">
        <span className="label">Priority</span>
        {Object.entries(PRESETS).map(([id, p]) => (
          <button key={id} type="button" className={"chip" + (preset === id ? " on" : "")} onClick={() => onPreset(id)}>
            {p.label}
          </button>
        ))}
        <button type="button" className="ghost slim" onClick={() => setCustomOpen(!customOpen)}>
          {customOpen ? "Hide custom weights" : "Custom Weights"}
        </button>
      </div>
      {customOpen && (
        <div className="weights">
          {["price", "rating", "popularity", "sentiment", "delivery"].map((k) => (
            <label key={k}>
              <span>{k[0].toUpperCase() + k.slice(1)} · {weights[k]}</span>
              <input type="range" min="0" max="100" value={weights[k]}
                onChange={(e) => onWeights({ ...weights, [k]: Number(e.target.value) })} />
            </label>
          ))}
        </div>
      )}
    </div>
  );
}
