// frontend/src/types/hazards.ts
import type { FeatureCollection, Geometry } from 'geojson';

export interface HazardProperties {
  id?: string;
  title?: string;
  mag?: number;
  size?: number;
  place?: string;
  time?: number;
  severity?: 'Low' | 'Medium' | 'High' | 'Extreme';
  hazardType?: 'earthquake' | 'wildfire' | 'flood' | 'aqi';
}

export type HazardFeatureCollection = FeatureCollection<Geometry, HazardProperties>;

export type LatLngTuple = [number, number];

export type FacilityKind = 'hospital' | 'fire_station' | 'shelter';
