/**
 * @workspace/api-zod - Shared API response schemas using Zod
 * Provides type-safe API contracts across the application
 */

import { z } from "zod";

// Health check response
export const HealthCheckResponse = z.object({
  status: z.string(),
  timestamp: z.string().optional(),
}).passthrough();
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

// Auth request schemas
export const RegisterUserBody = z.object({
  name: z.string(),
  email: z.string().email(),
  password: z.string().min(6),
  role: z.string().optional(),
}).passthrough();
export type RegisterUserBody = z.infer<typeof RegisterUserBody>;

export const LoginUserBody = z.object({
  email: z.string().email(),
  password: z.string(),
}).passthrough();
export type LoginUserBody = z.infer<typeof LoginUserBody>;

export const LoginUserResponse = z.object({
  token: z.string().optional(),
  user: z.any().optional(),
  msg: z.string().optional(),
}).passthrough();
export type LoginUserResponse = z.infer<typeof LoginUserResponse>;

export const GetCurrentUserResponse = z.object({
  id: z.number().optional(),
  name: z.string().optional(),
  email: z.string().optional(),
  role: z.string().optional(),
}).passthrough();
export type GetCurrentUserResponse = z.infer<typeof GetCurrentUserResponse>;

// Analytics request/response schemas
export const PredictRiskBody = z.object({
  studentId: z.number(),
  courseId: z.number(),
}).passthrough();
export type PredictRiskBody = z.infer<typeof PredictRiskBody>;

export const PredictRiskResponse = z.object({
  riskLevel: z.string(),
  score: z.number(),
  confidence: z.number().optional(),
}).passthrough();
export type PredictRiskResponse = z.infer<typeof PredictRiskResponse>;

export const GetRecommendationsBody = z.object({
  studentId: z.number(),
  courseId: z.number().optional(),
}).passthrough();
export type GetRecommendationsBody = z.infer<typeof GetRecommendationsBody>;

export const GetRecommendationsResponse = z.object({
  recommendations: z.array(z.any()).optional(),
  data: z.any().optional(),
}).passthrough();
export type GetRecommendationsResponse = z.infer<typeof GetRecommendationsResponse>;

// Message schemas
export const GetMessagesResponse = z.object({
  messages: z.array(z.any()).optional(),
  data: z.any().optional(),
}).passthrough();
export type GetMessagesResponse = z.infer<typeof GetMessagesResponse>;

export const SendMessageBody = z.object({
  recipientId: z.number(),
  content: z.string(),
}).passthrough();
export type SendMessageBody = z.infer<typeof SendMessageBody>;

export const GetContactsResponse = z.object({
  contacts: z.array(z.any()).optional(),
  data: z.any().optional(),
}).passthrough();
export type GetContactsResponse = z.infer<typeof GetContactsResponse>;

// Admin schemas
export const GetAdminOverviewResponse = z.object({
  totalUsers: z.number().optional(),
  totalCourses: z.number().optional(),
  activeStudents: z.number().optional(),
  data: z.any().optional(),
}).passthrough();
export type GetAdminOverviewResponse = z.infer<typeof GetAdminOverviewResponse>;

export const ListUsersResponse = z.object({
  users: z.array(z.any()).optional(),
  total: z.number().optional(),
  data: z.any().optional(),
}).passthrough();
export type ListUsersResponse = z.infer<typeof ListUsersResponse>;

export const UpdateUserBody = z.object({
  id: z.number(),
  name: z.string().optional(),
  email: z.string().optional(),
  role: z.string().optional(),
}).passthrough();
export type UpdateUserBody = z.infer<typeof UpdateUserBody>;

export const CreateCourseBody = z.object({
  title: z.string(),
  code: z.string().optional(),
  department: z.string().optional(),
  lecturer: z.string().optional(),
}).passthrough();
export type CreateCourseBody = z.infer<typeof CreateCourseBody>;

export const EnrollStudentBody = z.object({
  studentId: z.number(),
  courseId: z.number(),
}).passthrough();
export type EnrollStudentBody = z.infer<typeof EnrollStudentBody>;

export const ListCoursesResponse = z.object({
  courses: z.array(z.any()).optional(),
  total: z.number().optional(),
  data: z.any().optional(),
}).passthrough();
export type ListCoursesResponse = z.infer<typeof ListCoursesResponse>;

// Teacher schemas
export const GetTeacherCoursesResponse = z.object({
  courses: z.array(z.any()).optional(),
  data: z.any().optional(),
}).passthrough();
export type GetTeacherCoursesResponse = z.infer<typeof GetTeacherCoursesResponse>;

export const GetCourseStudentsResponse = z.object({
  students: z.array(z.any()).optional(),
  courseId: z.number().optional(),
  data: z.any().optional(),
}).passthrough();
export type GetCourseStudentsResponse = z.infer<typeof GetCourseStudentsResponse>;

export const UpsertGradeBody = z.object({
  studentId: z.number(),
  courseId: z.number(),
  score: z.number(),
  type: z.string().optional(),
}).passthrough();
export type UpsertGradeBody = z.infer<typeof UpsertGradeBody>;

export const UpsertAttendanceBody = z.object({
  studentId: z.number(),
  courseId: z.number(),
  attended: z.boolean(),
  date: z.string().optional(),
}).passthrough();
export type UpsertAttendanceBody = z.infer<typeof UpsertAttendanceBody>;

const schemas = {
  HealthCheckResponse,
  GetAnalyticsResponse,
  GetStudentDashboardResponse,
  AuthResponse,
  MessageResponse,
  ListResponse,
  RegisterUserBody,
  LoginUserBody,
  LoginUserResponse,
  GetCurrentUserResponse,
  PredictRiskBody,
  PredictRiskResponse,
  GetRecommendationsBody,
  GetRecommendationsResponse,
  GetMessagesResponse,
  SendMessageBody,
  GetContactsResponse,
  GetAdminOverviewResponse,
  ListUsersResponse,
  UpdateUserBody,
  CreateCourseBody,
  EnrollStudentBody,
  ListCoursesResponse,
  GetTeacherCoursesResponse,
  GetCourseStudentsResponse,
  UpsertGradeBody,
  UpsertAttendanceBody,
} as const;

export default schemas;
