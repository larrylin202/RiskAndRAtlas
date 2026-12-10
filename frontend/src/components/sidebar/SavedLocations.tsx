import React, { useState } from "react";
import DataRow from "./DataRow";
import { MapPinIcon } from "./icons";
import type { SavedLocations as Saved } from "../../services/account";
import type { LatLngTuple } from "../../types/hazards";

interface SavedLocationsProps {
  locations: Saved;
  error: string | null;
  // Currently shown location, which the Save button stores
  location: LatLngTuple | null;
  locationLabel: string | null;
  onSave: (name: string, lat: number, lon: number) => void;
  onRemove: (name: string) => void;
  onGo: (name: string, lat: number, lon: number) => void;
  isOpen: boolean;
  onToggle: () => void;
}

// 30% smaller than the 40px default
const SmallPin: React.FC<React.SVGProps<SVGSVGElement>> = (props) => (
  <MapPinIcon {...props} width={28} height={28} />
);

// "/" can't travel in the URL path the backend routes on
const cleanName = (name: string) =>
  name.replace(/\//g, "-").trim().slice(0, 100);

export const SavedLocations: React.FC<SavedLocationsProps> = ({
  locations,
  error,
  location,
  locationLabel,
  onSave,
  onRemove,
  onGo,
  isOpen,
  onToggle,
}) => {
  const [name, setName] = useState("");
  const names = Object.keys(locations);
  const finalName = cleanName(name || locationLabel || "");

  return (
    <section aria-label="Saved locations" style={{ marginTop: 'var(--space-3)' }}>
      <div className="row-list">
        <DataRow
          icon={SmallPin}
          label="Saved Locations"
          isOpen={isOpen}
          onToggle={onToggle}
        >
          {location && (
            <form
              className="account-field"
              onSubmit={(e) => {
                e.preventDefault();
                if (!finalName) return;
                onSave(finalName, location[0], location[1]);
                setName("");
              }}
            >
              <input
                aria-label="Name for this location"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder={locationLabel ?? "Name"}
                maxLength={100}
              />
              <button
                type="submit"
                className="account-button"
                disabled={!finalName}
              >
                Save current location
              </button>
            </form>
          )}
          {error && (
            <p role="alert" className="sidebar-error">
              {error}
            </p>
          )}
          {names.length === 0 ? (
            <p className="score-caption">
              {location
                ? "Nothing saved yet."
                : "Choose a location to save it."}
            </p>
          ) : (
            <ul className="row-list" style={{ listStyle: "none", padding: 0 }}>
              {names.map((n) => (
                <li
                  key={n}
                  style={{ display: "flex", gap: 8, alignItems: "center" }}
                >
                  <button
                    type="button"
                    className="account-link"
                    style={{ flex: 1, textAlign: "left" }}
                    onClick={() => onGo(n, locations[n].lat, locations[n].lon)}
                  >
                    {n}
                  </button>
                  <button
                    type="button"
                    className="account-link"
                    aria-label={`Remove ${n}`}
                    onClick={() => onRemove(n)}
                  >
                    ✕
                  </button>
                </li>
              ))}
            </ul>
          )}
        </DataRow>
      </div>
    </section>
  );
};

export default SavedLocations;
