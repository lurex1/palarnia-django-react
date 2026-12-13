import RouteMap from "./RouteMap";

const zl = (kwota) => `${Number(kwota).toLocaleString("pl-PL", { minimumFractionDigits: 2, maximumFractionDigits: 2 })} zł`;
const km = (wartosc) => `${Number(wartosc).toLocaleString("pl-PL")} km`;

function czas(godziny) {
  const minuty = Math.round(Number(godziny) * 60);
  return `${Math.floor(minuty / 60)} h ${minuty % 60} min`;
}

export default function QuoteResult({ quote }) {
  const koszty = [
    ["Paliwo", quote.fuel_cost],
    ["Myto e-TOLL", quote.toll_cost],
    ["Kierowca", quote.driver_cost],
    ["Koszt razem", quote.cost_total],
    ["Narzut (marża)", quote.margin],
  ];

  return (
    <section style={styles.wrap}>
      <div style={styles.stats}>
        <Stat label="Dystans (ciężarówka)" value={km(quote.distance_km)} />
        <Stat label="Czas jazdy" value={czas(quote.duration_h)} />
        <Stat label="Odcinki płatne" value={km(quote.toll_km)} />
      </div>

      <RouteMap geometry={quote.geometry} startLabel={quote.origin_label} endLabel={quote.destination_label} />

      <div style={styles.costs}>
        {koszty.map(([nazwa, kwota]) => (
          <div key={nazwa} style={styles.row}>
            <span>{nazwa}</span>
            <span>{zl(kwota)}</span>
          </div>
        ))}
        <div style={{ ...styles.row, ...styles.total }}>
          <span>Cena dla zleceniodawcy (netto)</span>
          <span>{zl(quote.price_net)}</span>
        </div>
      </div>
    </section>
  );
}

function Stat({ label, value }) {
  return (
    <div style={styles.stat}>
      <span style={styles.statLabel}>{label}</span>
      <strong style={styles.statValue}>{value}</strong>
    </div>
  );
}

const styles = {
  wrap: { display: "flex", flexDirection: "column", gap: 20, marginTop: 28 },
  stats: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 16 },
  stat: { background: "#fff", borderRadius: 14, padding: 20, boxShadow: "0 2px 10px rgba(44,30,22,0.06)", display: "flex", flexDirection: "column", gap: 4 },
  statLabel: { fontSize: 12, textTransform: "uppercase", letterSpacing: 0.5, color: "#8c7a6e" },
  statValue: { fontSize: 22, color: "#2c1e16" },
  costs: { background: "#fff", borderRadius: 14, padding: "8px 24px", boxShadow: "0 2px 10px rgba(44,30,22,0.06)" },
  row: { display: "flex", justifyContent: "space-between", padding: "12px 0", borderBottom: "1px solid #f0ebe6", fontSize: 15 },
  total: { borderBottom: "none", fontSize: 19, fontWeight: 800, color: "#9a3412" },
};
