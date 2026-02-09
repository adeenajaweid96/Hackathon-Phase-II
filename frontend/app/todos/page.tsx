/**
 * Todos Page
 *
 * Main page for displaying and managing todos.
 * Server Component wrapper that includes the new Dashboard.
 */

import type { Metadata } from 'next';
import { DashboardPage } from './DashboardPage';

// ============================================================================
// Metadata
// ============================================================================

export const metadata: Metadata = {
  title: 'My Tasks - Dashboard',
  description: 'Manage your tasks and track your progress',
};

// ============================================================================
// Page Component
// ============================================================================

export default function TodosPage() {
  return <DashboardPage />;
}
