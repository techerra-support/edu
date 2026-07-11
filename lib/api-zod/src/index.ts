/**
 * @workspace/api-zod - Shared API response schemas using Zod
 * Provides type-safe API contracts across the application
 */

import { z } from "zod";

// Health check response
export const HealthCheckResponse = z.object({
  status: z.string(),
  timestamp: z.string(),
});
export type HealthCheckResponse = z.infer<typeof HealthCheckResponse>;

// Analytics response
export const GetAnalyticsResponse = z.object({
  data: z.any(),
}).passthrough();
export type GetAnalyticsResponse = z.infer<typeof GetAnalyticsResponse>;

// Student dashboard response
export const GetStudentDashboardResponse = z.object({
  courses: z.array(z.any()).optional(),
  grades: z.array(z.any()).optional(),
  analytics: z.any().optional(),
}).passthrough();
export type GetStudentDashboardResponse = z.infer<typeof GetStudentDashboardResponse>;

// Auth response
export const AuthResponse = z.object({
  token: z.string().optional(),
  user: z.any().optional(),
}).passthrough();
export type AuthResponse = z.infer<typeof AuthResponse>;

// Generic message response
export const MessageResponse = z.object({
  message: z.string(),
  data: z.any().optional(),
}).passthrough();
export type MessageResponse = z.infer<typeof MessageResponse>;

// Generic list response
export const ListResponse = z.object({
  items: z.array(z.any()),
  total: z.number(),
}).passthrough();
export type ListResponse = z.infer<typeof ListResponse>;

const schemas = {
  HealthCheckResponse,
  GetAnalyticsResponse,
  GetStudentDashboardResponse,
  AuthResponse,
  MessageResponse,
  ListResponse,
} as const;

export default schemas;
