export default function FeatureButton({ icon, label, color, onClick }) {
  return (
    <button
      className="feature-btn"
      style={{ backgroundColor: color }}
      onClick={onClick}
    >
      <div className="feature-icon">{icon}</div>
      <div className="feature-label">{label}</div>
    </button>
  );
}
