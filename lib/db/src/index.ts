/**
 * @workspace/db - Shared database schemas and utilities
 * Provides Drizzle ORM table definitions and database connection
 */

import type { BetterSqlite3Database } from 'drizzle-orm/better-sqlite3';

// Database connection (placeholder - will be initialized at runtime)
export const db: any = null;

// Table schema definitions (placeholders for actual Drizzle ORM tables)
export const usersTable: any = null;
export const coursesTable: any = null;
export const enrollmentsTable: any = null;
export const gradesTable: any = null;
export const attendanceTable: any = null;
export const messagesTable: any = null;

export type Database = BetterSqlite3Database | any;

export default { db, usersTable, coursesTable, enrollmentsTable, gradesTable, attendanceTable, messagesTable };
