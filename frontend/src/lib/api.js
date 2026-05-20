const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export async function fetchMapData() {
  const response = await fetch(`${API_BASE}/api/map-data`);
  if (!response.ok) {
    throw new Error(`Failed to load map data: ${response.status}`);
  }
  return response.json();
}
