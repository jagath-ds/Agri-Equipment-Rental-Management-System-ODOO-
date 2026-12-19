import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { useMe } from '@/hooks/useMe';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';

// Shared layout shell used by every role (Admin, Owner, Staff, Operator, Farmer).
export function AppLayout() {
  const { data: me } = useMe();
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      <Sidebar open={drawerOpen} onClose={() => setDrawerOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar me={me} onOpenMenu={() => setDrawerOpen(true)} />
        <main className="flex-1 p-4 sm:p-6">
          <div className="mx-auto max-w-7xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
