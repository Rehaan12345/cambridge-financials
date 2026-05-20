import { CircleMarker, Tooltip } from "react-leaflet";
import { HoverCard } from "./HoverCard";

export function DonorBubbleLayer({ donors, onSelect, selectedDonorId }) {
  return donors.map((donor) => (
    <CircleMarker
      key={donor.id}
      center={[donor.lat, donor.lon]}
      radius={donor.bubble_size}
      pathOptions={{
        color: selectedDonorId === donor.id ? "#1f486d" : "#ffffff",
        weight: selectedDonorId === donor.id ? 3 : 2,
        fillColor: "#5bb9ff",
        fillOpacity: 0.92,
      }}
      eventHandlers={{ click: () => onSelect(donor.id) }}
    >
      <Tooltip direction="top" offset={[0, -8]} opacity={1} permanent={false}>
        <HoverCard contributor={donor.contributor} date={donor.date_label} amount={donor.total_amount} />
      </Tooltip>
    </CircleMarker>
  ));
}
