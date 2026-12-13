import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Polyline, TileLayer, Tooltip, useMap } from "react-leaflet";

const SRODEK_POLSKI = [52.0, 19.4];

function FitToRoute({ geometry }) {
  const map = useMap();
  useEffect(() => {
    if (geometry.length > 1) map.fitBounds(geometry, { padding: [30, 30] });
  }, [geometry, map]);
  return null;
}

export default function RouteMap({ geometry, startLabel, endLabel }) {
  const start = geometry[0];
  const end = geometry[geometry.length - 1];

  return (
    <MapContainer center={SRODEK_POLSKI} zoom={6} style={{ height: 380, borderRadius: 14 }} scrollWheelZoom={false}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <Polyline positions={geometry} pathOptions={{ color: "#b45309", weight: 5 }} />
      <CircleMarker center={start} radius={8} pathOptions={{ color: "#16a34a", fillOpacity: 1 }}>
        <Tooltip>Załadunek: {startLabel}</Tooltip>
      </CircleMarker>
      <CircleMarker center={end} radius={8} pathOptions={{ color: "#b91c1c", fillOpacity: 1 }}>
        <Tooltip>Rozładunek: {endLabel}</Tooltip>
      </CircleMarker>
      <FitToRoute geometry={geometry} />
    </MapContainer>
  );
}
