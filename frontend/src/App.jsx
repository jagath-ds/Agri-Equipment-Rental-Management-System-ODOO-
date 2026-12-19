import { Navigate, Route, Routes } from 'react-router-dom';
import { getToken } from '@/api/client';
import { useMe } from '@/hooks/useMe';
import { computeLandingPath } from '@/hooks/usePermissions';
import { AppLayout } from '@/layout/AppLayout';
import { RouteGuard } from '@/components/RouteGuard';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { LoginPage } from '@/pages/login/LoginPage';
import { NotFoundPage } from '@/pages/NotFoundPage';
import { FieldsPage } from '@/pages/farmer/FieldsPage';
import { BookMachinePage } from '@/pages/farmer/BookMachinePage';
import { BookingsPage } from '@/pages/farmer/BookingsPage';
import { BookingDetailPage } from '@/pages/farmer/BookingDetailPage';
import { NotificationsPage } from '@/pages/farmer/NotificationsPage';
import { BillsPage } from '@/pages/farmer/BillsPage';
import { CallbacksPage } from '@/pages/staff/CallbacksPage';
import { FarmersPage } from '@/pages/staff/FarmersPage';
import { ScheduleBoardPage } from '@/pages/staff/ScheduleBoardPage';
import { SendMessagesPage } from '@/pages/staff/SendMessagesPage';
import { MachinesPage } from '@/pages/staff/MachinesPage';
import { ToolsCounterPage } from '@/pages/staff/ToolsCounterPage';
import { BillingDeskPage } from '@/pages/staff/BillingDeskPage';
import { DayPlanPage } from '@/pages/operator/DayPlanPage';
import { JobScreenPage } from '@/pages/operator/JobScreenPage';
import { DieselPage } from '@/pages/operator/DieselPage';
import { BreakdownPage } from '@/pages/operator/BreakdownPage';
import { OwnerDashboardPage } from '@/pages/owner/OwnerDashboardPage';
import { FinancesPage } from '@/pages/owner/FinancesPage';
import { SetupPage } from '@/pages/admin/SetupPage';
import { UsersPage } from '@/pages/admin/UsersPage';
import { PermissionsGridPage } from '@/pages/admin/PermissionsGridPage';
import { LogsViewerPage } from '@/pages/admin/LogsViewerPage';

// Redirects root path "/" to the user's permission-based landing screen or /login.
function HomeRedirect() {
  const token = getToken();
  const { data: me, isLoading } = useMe();
  if (!token) return <Navigate to="/login" replace />;
  if (isLoading) return <PageSkeleton />;
  return <Navigate to={computeLandingPath(me?.permissions)} replace />;
}

// Root router mapping every v4 module route inside one shared layout and permission guard.
export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<HomeRedirect />} />

      <Route
        element={
          <RouteGuard>
            <AppLayout />
          </RouteGuard>
        }
      >
        <Route
          path="/bookings"
          element={
            <RouteGuard module="bookings">
              <BookingsPage />
            </RouteGuard>
          }
        />
        <Route
          path="/bookings/new"
          element={
            <RouteGuard module="bookings" requireAction="create">
              <BookMachinePage />
            </RouteGuard>
          }
        />
        <Route
          path="/bookings/:id"
          element={
            <RouteGuard module="bookings">
              <BookingDetailPage />
            </RouteGuard>
          }
        />
        <Route
          path="/fields"
          element={
            <RouteGuard module="fields">
              <FieldsPage />
            </RouteGuard>
          }
        />
        <Route
          path="/notifications"
          element={
            <RouteGuard module="notifications">
              <NotificationsPage />
            </RouteGuard>
          }
        />
        <Route
          path="/bills"
          element={
            <RouteGuard module="bills">
              <BillsPage />
            </RouteGuard>
          }
        />

        {/* Phase 3: Staff / Call Desk */}
        <Route
          path="/callbacks"
          element={
            <RouteGuard module="callbacks">
              <CallbacksPage />
            </RouteGuard>
          }
        />
        <Route
          path="/schedule"
          element={
            <RouteGuard module="bookings" requireAllScope>
              <ScheduleBoardPage />
            </RouteGuard>
          }
        />
        <Route
          path="/send-messages"
          element={
            <RouteGuard module="notifications" requireAction="create" requireAllScope>
              <SendMessagesPage />
            </RouteGuard>
          }
        />
        <Route
          path="/farmers"
          element={
            <RouteGuard module="farmers" requireAllScope>
              <FarmersPage />
            </RouteGuard>
          }
        />
        <Route
          path="/machines"
          element={
            <RouteGuard module="machines" requireAllScope>
              <MachinesPage />
            </RouteGuard>
          }
        />
        <Route
          path="/tools"
          element={
            <RouteGuard module="tools" requireAllScope>
              <ToolsCounterPage />
            </RouteGuard>
          }
        />
        <Route
          path="/payments"
          element={
            <RouteGuard module="payments" requireAllScope>
              <BillingDeskPage />
            </RouteGuard>
          }
        />

        {/* Phase 4: Operator phone screens */}
        <Route
          path="/jobs"
          element={
            <RouteGuard module="jobs">
              <DayPlanPage />
            </RouteGuard>
          }
        />
        <Route
          path="/jobs/:id"
          element={
            <RouteGuard module="jobs">
              <JobScreenPage />
            </RouteGuard>
          }
        />
        <Route
          path="/diesel"
          element={
            <RouteGuard module="diesel">
              <DieselPage />
            </RouteGuard>
          }
        />
        <Route
          path="/repairs"
          element={
            <RouteGuard module="repairs">
              <BreakdownPage />
            </RouteGuard>
          }
        />

        {/* Phase 5: Owner & Admin */}
        <Route
          path="/dashboard"
          element={
            <RouteGuard module="reports" requireAllScope>
              <OwnerDashboardPage />
            </RouteGuard>
          }
        />
        <Route
          path="/finances"
          element={
            <RouteGuard module="finances" requireAllScope>
              <FinancesPage />
            </RouteGuard>
          }
        />
        <Route
          path="/admin/users"
          element={
            <RouteGuard module="users" requireAllScope>
              <UsersPage />
            </RouteGuard>
          }
        />
        <Route
          path="/admin/setup"
          element={
            <RouteGuard module="machines" requireAction="create" requireAllScope>
              <SetupPage />
            </RouteGuard>
          }
        />
        <Route
          path="/admin/permissions"
          element={
            <RouteGuard module="permissions" requireAllScope>
              <PermissionsGridPage />
            </RouteGuard>
          }
        />
        <Route
          path="/admin/logs"
          element={
            <RouteGuard module="logs" requireAllScope>
              <LogsViewerPage />
            </RouteGuard>
          }
        />
      </Route>

      <Route path="/not-found" element={<NotFoundPage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default App;
