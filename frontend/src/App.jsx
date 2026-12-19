import { Navigate, Route, Routes } from 'react-router-dom';
import { getToken } from '@/api/client';
import { useMe } from '@/hooks/useMe';
import { computeLandingPath } from '@/hooks/usePermissions';
import { AppLayout } from '@/layout/AppLayout';
import { RouteGuard } from '@/components/RouteGuard';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';
import { LoginPage } from '@/pages/login/LoginPage';
import { PhasePlaceholderPage } from '@/pages/PhasePlaceholderPage';
import { NotFoundPage } from '@/pages/NotFoundPage';
import { FieldsPage } from '@/pages/farmer/FieldsPage';
import { BookMachinePage } from '@/pages/farmer/BookMachinePage';
import { BookingsPage } from '@/pages/farmer/BookingsPage';
import { BookingDetailPage } from '@/pages/farmer/BookingDetailPage';
import { NotificationsPage } from '@/pages/farmer/NotificationsPage';
import { BillsPage } from '@/pages/farmer/BillsPage';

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
              <PhasePlaceholderPage titleKey="nav.modules.callbacks" module="callbacks" phase={3} />
            </RouteGuard>
          }
        />
        <Route
          path="/schedule"
          element={
            <RouteGuard module="bookings" requireAllScope>
              <PhasePlaceholderPage titleKey="nav.modules.schedule" module="bookings" phase={3} />
            </RouteGuard>
          }
        />
        <Route
          path="/send-messages"
          element={
            <RouteGuard module="notifications" requireAction="create" requireAllScope>
              <PhasePlaceholderPage titleKey="nav.modules.sendMessages" module="notifications" phase={3} />
            </RouteGuard>
          }
        />
        <Route
          path="/farmers"
          element={
            <RouteGuard module="farmers">
              <PhasePlaceholderPage titleKey="nav.modules.farmers" module="farmers" phase={3} />
            </RouteGuard>
          }
        />
        <Route
          path="/machines"
          element={
            <RouteGuard module="machines">
              <PhasePlaceholderPage titleKey="nav.modules.machines" module="machines" phase={3} />
            </RouteGuard>
          }
        />
        <Route
          path="/tools"
          element={
            <RouteGuard module="tools">
              <PhasePlaceholderPage titleKey="nav.modules.tools" module="tools" phase={3} />
            </RouteGuard>
          }
        />
        <Route
          path="/payments"
          element={
            <RouteGuard module="payments">
              <PhasePlaceholderPage titleKey="nav.modules.payments" module="payments" phase={3} />
            </RouteGuard>
          }
        />

        {/* Phase 4: Operator phone screens */}
        <Route
          path="/jobs"
          element={
            <RouteGuard module="jobs">
              <PhasePlaceholderPage titleKey="nav.modules.jobs" module="jobs" phase={4} />
            </RouteGuard>
          }
        />
        <Route
          path="/diesel"
          element={
            <RouteGuard module="diesel">
              <PhasePlaceholderPage titleKey="nav.modules.diesel" module="diesel" phase={4} />
            </RouteGuard>
          }
        />
        <Route
          path="/repairs"
          element={
            <RouteGuard module="repairs">
              <PhasePlaceholderPage titleKey="nav.modules.repairs" module="repairs" phase={4} />
            </RouteGuard>
          }
        />

        {/* Phase 5: Owner & Admin */}
        <Route
          path="/dashboard"
          element={
            <RouteGuard module="reports">
              <PhasePlaceholderPage titleKey="nav.modules.dashboard" module="reports" phase={5} />
            </RouteGuard>
          }
        />
        <Route
          path="/finances"
          element={
            <RouteGuard module="finances">
              <PhasePlaceholderPage titleKey="nav.modules.finances" module="finances" phase={5} />
            </RouteGuard>
          }
        />
        <Route
          path="/admin/users"
          element={
            <RouteGuard module="users">
              <PhasePlaceholderPage titleKey="nav.modules.users" module="users" phase={5} />
            </RouteGuard>
          }
        />
        <Route
          path="/admin/permissions"
          element={
            <RouteGuard module="permissions">
              <PhasePlaceholderPage titleKey="nav.modules.permissions" module="permissions" phase={5} />
            </RouteGuard>
          }
        />
        <Route
          path="/admin/logs"
          element={
            <RouteGuard module="logs">
              <PhasePlaceholderPage titleKey="nav.modules.logs" module="logs" phase={5} />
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
