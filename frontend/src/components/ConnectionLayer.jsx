import { Polyline } from "react-leaflet";

export function ConnectionLayer({ links }) {
  return links.map((link) => (
    <Polyline
      key={link.id}
      positions={[
        [link.from_lat, link.from_lon],
        [link.to_lat, link.to_lon],
      ]}
      pathOptions={{
        color: "#7ab7dd",
        weight: 1.5,
        opacity: 0.55,
      }}
    />
  ));
}
