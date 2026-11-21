/**
 * Typed BatIQ API contract.
 *
 * `schema.d.ts` is generated from the FastAPI OpenAPI document
 * (`python scripts/export_openapi.py && npm run contracts`); do not edit it by hand.
 * This module re-exports it with short aliases for the web client.
 */
import type { components, operations, paths } from "./schema";

export type { components, operations, paths };

export type Schemas = components["schemas"];

export type ActionType = Schemas["SessionOut"]["action_type"];
export type SessionStatus = Schemas["SessionOut"]["status"];
export type Availability = Schemas["MetricOut"]["availability"];

export type ErrorBody = Schemas["ErrorBody"];
export type ErrorResponse = Schemas["ErrorResponse"];

export type Preferences = Schemas["Preferences"];
export type PreferencesPatch = Schemas["PreferencesPatch"];
export type ConsentRequest = Schemas["ConsentRequest"];
export type UserOut = Schemas["UserOut"];
export type DataDeletionResult = Schemas["DataDeletionResult"];

export type VideoInfoOut = Schemas["VideoInfoOut"];
export type WarningOut = Schemas["WarningOut"];
export type QualityOut = Schemas["QualityOut"];
export type RolesOut = Schemas["RolesOut"];
export type EventOut = Schemas["EventOut"];
export type MetricFlag = Schemas["MetricFlag"];
export type MetricOut = Schemas["MetricOut"];
export type SeriesOut = Schemas["SeriesOut"];
export type MetricDefinitionOut = Schemas["MetricDefinitionOut"];

export type DrillOut = Schemas["DrillOut"];
export type Observation = Schemas["Observation"];
export type PriorityCue = Schemas["PriorityCue"];
export type FeedbackDrill = Schemas["FeedbackDrill"];
export type FeedbackContent = Schemas["FeedbackContent"];
export type FeedbackOut = Schemas["FeedbackOut"];

export type JobOut = Schemas["JobOut"];
export type MediaLinks = Schemas["MediaLinks"];
export type SessionError = Schemas["SessionError"];
export type SessionOut = Schemas["SessionOut"];
export type AnalysisOut = Schemas["AnalysisOut"];
export type SessionSummaryMetric = Schemas["SessionSummaryMetric"];
export type SessionListItem = Schemas["SessionListItem"];
export type SessionList = Schemas["SessionList"];
export type TrendPoint = Schemas["TrendPoint"];
export type TrendOut = Schemas["TrendOut"];

export type AnalyzeRequest = Schemas["AnalyzeRequest"];
export type EventCorrection = Schemas["EventCorrection"];
export type EventsPatch = Schemas["EventsPatch"];
export type HealthOut = Schemas["HealthOut"];
export type UploadLimits = Schemas["UploadLimits"];

/** Landmark payload served by `GET /sessions/{id}/landmarks` (batiq.landmarks.v1). */
export interface LandmarksPayload {
  format: "batiq.landmarks.v1";
  coordinate_space: "normalized_image_xy_y_down";
  width: number;
  height: number;
  landmark_names: string[];
  skeleton_edges: [number, number][];
  model: { name: string; version?: string; variant?: string };
  smoothing: string;
  frame_fields: string[];
  /** [t_ms, detected (0|1), raw [[x, y, visibility]] | null, smoothed [[x, y]] | null] */
  frames: [number, 0 | 1, [number, number, number][] | null, [number, number][] | null][];
}
