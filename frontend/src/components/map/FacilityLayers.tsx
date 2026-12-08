import React, { useCallback, useEffect, useRef, useState } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Marker, Popup, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import type { Point } from 'geojson';

import { FireStationIcon, HospitalIcon, ShelterIcon } from '../sidebar/icons';
import { apiUrl } from '../../services/apiBase';
import type { FacilityKind, HazardFeatureCollection } from '../../types/hazards';

const FACILITY_STYLE: Record<FacilityKind, { Icon: React.ComponentType<React.SVGProps<SVGSVGElement>>; color: string; label: string }> = {
  hospital: { Icon: HospitalIcon, color: '#dc2626', label: 'Hospital' },
  fire_station: { Icon: FireStationIcon, color: '#ea580c', label: 'Fire station' },
  shelter: { Icon: ShelterIcon, color: '#2563eb', label: 'Shelter' },
};

// Same icons as the sidebar rows, on a coloured disc
const ICONS = Object.fromEntries(
  (Object.keys(FACILITY_STYLE) as FacilityKind[]).map((kind) => {
    const { Icon, color } = FACILITY_STYLE[kind];
    const html = renderToStaticMarkup(
      <div style={{ width: 28, height: 28, borderRadius: '50%', background: '#fff', color, border: `2px solid ${color}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 1px 3px rgba(0,0,0,.4)' }}>
        <Icon width={16} height={16} />
      </div>
    );
    return [kind, L.divIcon({ className: '', html, iconSize: [28, 28], iconAnchor: [14, 14], popupAnchor: [0, -14] })];
  })
) as Record<FacilityKind, L.DivIcon>;

// The backend rejects boxes wider than 0.5 degrees; snapping outward to a 0.05 grid (so small pans
// reuse its cache) can add up to 0.1, so only fetch when the view is at most 0.4 across.
const MAX_VIEW_SPAN_DEG = 0.4;
const GRID_DEG = 0.05;
const snap = (value: number, round: (n: number) => number) => Number((round(value / GRID_DEG) * GRID_DEG).toFixed(2));
const clamp = (value: number, limit: number) => Math.max(-limit, Math.min(limit, value));

interface FacilityLayersProps {
  kinds: FacilityKind[];
}

// Loads the enabled facility types for the current map view (zoomed in far enough) and draws them
export const FacilityLayers: React.FC<FacilityLayersProps> = ({ kinds }) => {
  const map = useMap();
  const [data, setData] = useState<Partial<Record<FacilityKind, HazardFeatureCollection>>>({});
  const controllerRef = useRef<AbortController | null>(null);

  const load = useCallback(() => {
    controllerRef.current?.abort(); // a newer view supersedes any request still in flight
    if (kinds.length === 0) return;
    const b = map.getBounds();
    if (b.getNorth() - b.getSouth() > MAX_VIEW_SPAN_DEG || b.getEast() - b.getWest() > MAX_VIEW_SPAN_DEG) return;
    const query = new URLSearchParams({
      south: String(clamp(snap(b.getSouth(), Math.floor), 90)),
      west: String(clamp(snap(b.getWest(), Math.floor), 180)),
      north: String(clamp(snap(b.getNorth(), Math.ceil), 90)),
      east: String(clamp(snap(b.getEast(), Math.ceil), 180)),
    });

    const controller = new AbortController();
    controllerRef.current = controller;
    // One at a time: public Overpass servers reject parallel requests from the same client
    (async () => {
      for (const kind of kinds) {
        try {
          const res = await fetch(apiUrl(`/api/hazards/facilities?type=${kind}&${query}`), { signal: controller.signal });
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const collection = (await res.json()) as HazardFeatureCollection;
          setData((current) => ({ ...current, [kind]: collection }));
        } catch (err) {
          if (controller.signal.aborted) return;
          console.error(`Failed to load ${kind} facilities:`, err);
        }
      }
    })();
  }, [kinds, map]);

  // Reload when the toggles change, and again after each pan/zoom
  useEffect(() => {
    load();
    return () => controllerRef.current?.abort();
  }, [load]);
  useMapEvents({ moveend: () => { load(); } });

  return (
    <>
      {kinds.flatMap((kind) =>
        (data[kind]?.features ?? []).map((feature) => {
          const [lon, lat] = (feature.geometry as Point).coordinates;
          const { label } = FACILITY_STYLE[kind];
          return (
            <Marker key={`${kind}-${feature.id}`} position={[lat, lon]} icon={ICONS[kind]}>
              <Popup>
                <strong>{feature.properties.title ?? `Unnamed ${label.toLowerCase()}`}</strong>
                <br />
                {label}
              </Popup>
            </Marker>
          );
        })
      )}
    </>
  );
};

export default FacilityLayers;
