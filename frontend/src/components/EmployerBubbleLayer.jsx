import { CircleMarker, Tooltip } from "react-leaflet";

export function EmployerBubbleLayer({ employers, onSelect, selectedEmployerId }) {
  return employers.map((employer) => (
    <CircleMarker
      key={employer.id}
      center={[employer.lat, employer.lon]}
      radius={employer.bubble_size}
      pathOptions={{
        color: selectedEmployerId === employer.id ? "#29506d" : "#4b82a8",
        weight: selectedEmployerId === employer.id ? 3 : 2,
        fillColor: selectedEmployerId === employer.id ? "#79badf" : "#9fd2f2",
        fillOpacity: 0.82,
      }}
      eventHandlers={{ click: () => onSelect(employer.id) }}
    >
      <Tooltip direction="top" offset={[0, -8]} opacity={1}>
        <strong>{employer.name}</strong>
        <div>{employer.donor_count} donor connections</div>
      </Tooltip>
    </CircleMarker>
  ));
}
