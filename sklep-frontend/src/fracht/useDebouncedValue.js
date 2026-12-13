import { useEffect, useState } from "react";

// Wartość, która zmienia się dopiero po chwili bez pisania: mniej zapytań o podpowiedzi adresów.
export function useDebouncedValue(value, delayMs) {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delayMs);
    return () => clearTimeout(timer);
  }, [value, delayMs]);

  return debounced;
}
