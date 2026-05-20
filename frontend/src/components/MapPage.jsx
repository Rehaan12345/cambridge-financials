import { useEffect, useState } from "react";
import { GeoJSON, MapContainer, TileLayer, useMap } from "react-leaflet";
import { fetchMapData } from "../lib/api";
import { ConnectionLayer } from "./ConnectionLayer";
import { DetailSidebar } from "./DetailSidebar";
import { DonorBubbleLayer } from "./DonorBubbleLayer";
import { EmployerBubbleLayer } from "./EmployerBubbleLayer";
import { MapLegend } from "./MapLegend";

function FitBounds({ bounds }) {
  const map = useMap();

  useEffect(() => {
    if (!bounds) {
      return;
    }
    map.fitBounds(
      [
        [bounds.south, bounds.west],
        [bounds.north, bounds.east],
      ],
      { padding: [24, 24] },
    );
  }, [bounds, map]);

  return null;
}

export function MapPage() {
  const [state, setState] = useState({
    loading: true,
    error: null,
    data: null,
  });
  const [selection, setSelection] = useState(null);

  useEffect(() => {
    let active = true;
    fetchMapData()
      .then((data) => {
        if (!active) {
          return;
        }
        setState({ loading: false, error: null, data });
        setSelection(null);
      })
      .catch((error) => {
        if (!active) {
          return;
        }
        setState({ loading: false, error: error.message, data: null });
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <main className="page-shell">
      <section className="hero-panel">
        <div>
          <p className="eyebrow">Campaign Contribution Geography</p>
          <h1>Donor and employer relationships in Cambridge</h1>
          <p className="intro">
            Explore where donors live, where they work, and how large contributions connect those
            two places.
          </p>
        </div>
        <MapLegend />
      </section>

      {state.loading ? <div className="status-card">Loading map data…</div> : null}
      {state.error ? <div className="status-card error">{state.error}</div> : null}

      {!state.loading && !state.error && state.data ? (
        <section className="map-layout">
          <DetailSidebar
            selection={selection}
            data={state.data}
            onClose={() => setSelection(null)}
          />
          <section className="map-card">
            <MapContainer center={[42.3736, -71.1097]} zoom={13} className="map-view">
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              <FitBounds bounds={state.data.bounds} />
              {state.data.city_outline ? (
                <GeoJSON
                  data={state.data.city_outline}
                  style={{
                    color: "#3f769c",
                    weight: 2,
                    fillColor: "#bfe1f5",
                    fillOpacity: 0.14,
                  }}
                />
              ) : null}
              <ConnectionLayer links={state.data.links} />
              <EmployerBubbleLayer
                employers={state.data.employers}
                selectedEmployerId={selection?.type === "employer" ? selection.id : null}
                onSelect={(id) => setSelection({ type: "employer", id })}
              />
              <DonorBubbleLayer
                donors={state.data.donors}
                selectedDonorId={selection?.type === "donor" ? selection.id : null}
                onSelect={(id) => setSelection({ type: "donor", id })}
              />
            </MapContainer>
          </section>
        </section>
      ) : null}
    </main>
  );
}
