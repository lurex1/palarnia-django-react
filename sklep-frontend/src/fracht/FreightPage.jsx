import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { createFreightQuote } from "../api";
import AddressInput from "./AddressInput";
import QuoteResult from "./QuoteResult";

const POJAZDY = [
  { weight: "3.5", label: "Bus do 3,5 t" },
  { weight: "12", label: "Ciężarówka 12 t" },
  { weight: "24", label: "Ciężarówka 24 t" },
  { weight: "40", label: "Zestaw 40 t (ciągnik + naczepa)" },
];

export default function FreightPage() {
  const [start, setStart] = useState(null);
  const [cel, setCel] = useState(null);
  const [form, setForm] = useState({ weight_t: "40", height_m: "4", fuel_price: "5.60", margin_pct: "15" });
  const quote = useMutation({ mutationFn: createFreightQuote });

  const ustaw = (pole) => (e) => setForm((f) => ({ ...f, [pole]: e.target.value }));
  const canSubmit = start && cel && !quote.isPending;

  const submit = (e) => {
    e.preventDefault();
    if (canSubmit) quote.mutate({ start, cel, ...form });
  };

  return (
    <main style={styles.container}>
      <section style={styles.hero}>
        <h1 style={styles.title}>Wycena frachtu</h1>
        <p style={styles.subtitle}>
          Trasa liczona dla ciężarówki (tonaż i wysokość pojazdu), z odcinkami płatnymi do e-TOLL. Koszt paliwa,
          myta i kierowcy oraz cena z narzutem.
        </p>
      </section>

      <form onSubmit={submit} style={styles.form}>
        <div style={styles.grid2}>
          <AddressInput label="Załadunek" placeholder="np. Poznań, Głogowska 1" value={start} onSelect={setStart} />
          <AddressInput label="Rozładunek" placeholder="np. Gdańsk, port" value={cel} onSelect={setCel} />
        </div>

        <div style={styles.grid4}>
          <label style={styles.field}>
            <span style={styles.label}>Pojazd</span>
            <select value={form.weight_t} onChange={ustaw("weight_t")} style={styles.input}>
              {POJAZDY.map((p) => (
                <option key={p.weight} value={p.weight}>{p.label}</option>
              ))}
            </select>
          </label>
          <Pole label="Wysokość pojazdu (m)" value={form.height_m} onChange={ustaw("height_m")} step="0.1" />
          <Pole label="Cena ON netto (zł/l)" value={form.fuel_price} onChange={ustaw("fuel_price")} step="0.01" />
          <Pole label="Narzut (%)" value={form.margin_pct} onChange={ustaw("margin_pct")} step="1" />
        </div>

        <button type="submit" disabled={!canSubmit} style={{ ...styles.button, opacity: canSubmit ? 1 : 0.5 }}>
          {quote.isPending ? "Liczę trasę..." : "Wyceń fracht"}
        </button>
        {!start || !cel ? <p style={styles.hint}>Wybierz oba adresy z listy podpowiedzi.</p> : null}
      </form>

      {quote.isError && <div style={styles.error}>{quote.error.message}</div>}
      {quote.data && <QuoteResult quote={quote.data} />}

      <p style={styles.note}>
        Stawki są przykładowe (spalanie 30 l/100 km, e-TOLL 0,53 zł/km powyżej 3,5 t, kierowca 35 zł/h). Trasy:
        OpenRouteService, mapa: OpenStreetMap.
      </p>
    </main>
  );
}

function Pole({ label, value, onChange, step }) {
  return (
    <label style={styles.field}>
      <span style={styles.label}>{label}</span>
      <input type="number" min="0" step={step} value={value} onChange={onChange} style={styles.input} />
    </label>
  );
}

const styles = {
  container: { maxWidth: 1100, margin: "0 auto", padding: "0 24px 60px" },
  hero: { textAlign: "center", padding: "40px 0 24px" },
  title: { fontSize: 32, marginBottom: 8, color: "#2c1e16" },
  subtitle: { color: "#6f5e53", fontSize: 16, maxWidth: 680, margin: "0 auto" },
  form: { background: "#fff", borderRadius: 16, padding: 28, boxShadow: "0 4px 18px rgba(44,30,22,0.08)", display: "flex", flexDirection: "column", gap: 20 },
  grid2: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 16 },
  grid4: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 16 },
  field: { display: "flex", flexDirection: "column", gap: 6 },
  label: { fontSize: 13, fontWeight: 600, color: "#5c4d44" },
  input: { padding: "11px 12px", borderRadius: 8, border: "1px solid #d6ccc2", fontSize: 15, background: "#fff" },
  button: { alignSelf: "flex-start", background: "#2c1e16", color: "#fff", border: "none", borderRadius: 8, padding: "14px 28px", fontSize: 16, fontWeight: 700, cursor: "pointer" },
  hint: { margin: 0, fontSize: 13, color: "#8c7a6e" },
  error: { marginTop: 20, padding: "12px 18px", borderRadius: 8, background: "#fdecea", color: "#b71c1c", border: "1px solid #f5c6cb" },
  note: { marginTop: 28, fontSize: 13, color: "#8c7a6e", textAlign: "center" },
};
