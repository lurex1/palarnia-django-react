import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { searchAddresses } from "../api";
import { useDebouncedValue } from "./useDebouncedValue";

const MIN_ZNAKOW = 3;
const OPOZNIENIE_MS = 400;

export default function AddressInput({ label, placeholder, value, onSelect }) {
  const [text, setText] = useState(value?.label ?? "");
  const [isOpen, setIsOpen] = useState(false);
  const query = useDebouncedValue(text.trim(), OPOZNIENIE_MS);
  const shouldSearch = isOpen && query.length >= MIN_ZNAKOW && query !== value?.label;

  const suggestions = useQuery({
    queryKey: ["adresy", query],
    queryFn: () => searchAddresses(query),
    enabled: shouldSearch,
    staleTime: Infinity,
  });

  const choose = (place) => {
    setText(place.label);
    setIsOpen(false);
    onSelect(place);
  };

  return (
    <label style={styles.field}>
      <span style={styles.label}>{label}</span>
      <input
        value={text}
        placeholder={placeholder}
        onChange={(e) => {
          setText(e.target.value);
          setIsOpen(true);
          onSelect(null);
        }}
        style={styles.input}
      />
      {shouldSearch && (
        <ul style={styles.list}>
          {suggestions.isPending && <li style={styles.hint}>Szukam adresów...</li>}
          {suggestions.isError && <li style={styles.hint}>{suggestions.error.message}</li>}
          {suggestions.data?.length === 0 && <li style={styles.hint}>Brak wyników</li>}
          {suggestions.data?.map((place) => (
            <li key={`${place.lat},${place.lon}`}>
              <button type="button" onClick={() => choose(place)} style={styles.option}>
                {place.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </label>
  );
}

const styles = {
  field: { position: "relative", display: "flex", flexDirection: "column", gap: 6 },
  label: { fontSize: 13, fontWeight: 600, color: "#5c4d44" },
  input: { padding: "11px 12px", borderRadius: 8, border: "1px solid #d6ccc2", fontSize: 15 },
  list: {
    position: "absolute",
    top: "100%",
    left: 0,
    right: 0,
    zIndex: 1000,
    listStyle: "none",
    margin: "4px 0 0",
    padding: 4,
    background: "#fff",
    border: "1px solid #d6ccc2",
    borderRadius: 8,
    boxShadow: "0 8px 20px rgba(0,0,0,0.12)",
  },
  option: { width: "100%", textAlign: "left", padding: "8px 10px", background: "none", border: "none", cursor: "pointer", fontSize: 14 },
  hint: { padding: "8px 10px", fontSize: 14, color: "#7a6a60" },
};
