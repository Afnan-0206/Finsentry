import React, { useState, useEffect } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { TopNavbar } from './TopNavbar';
import { AlertDrawer } from '../alerts/AlertDrawer';
import { api } from '../../services/api';
import type { Alert } from '../../types';

export const Layout: React.FC = () => {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [unreadCount, setUnreadCount] = useState<number>(0);
  const [isAlertDrawerOpen, setIsAlertDrawerOpen] = useState<boolean>(false);
  const [isMobileSidebarOpen, setIsMobileSidebarOpen] = useState<boolean>(false);
  const location = useLocation();

  const fetchAlerts = async () => {
    try {
      const data = await api.getAlerts({ limit: 100 });
      if (Array.isArray(data)) {
        setAlerts(data);
        const unread = data.filter((a) => !a.is_read && !a.is_dismissed).length;
        setUnreadCount(unread);
      }
    } catch (err) {
      console.error('Failed to load alerts', err);
    }
  };

  useEffect(() => {
    fetchAlerts();
    const interval = setInterval(fetchAlerts, 30000);
    return () => clearInterval(interval);
  }, []);

  const getPageTitle = (pathname: string) => {
    switch (pathname) {
      case '/':
        return 'Financial Overview';
      case '/transactions':
        return 'Transaction Ledger';
      case '/subscriptions':
        return 'Recurring charges';
      case '/anomalies':
        return 'Unusual spending';
      case '/duplicates':
        return 'Possible duplicate charges';
      case '/forecasting':
        return 'Cash-flow estimates';
      case '/recommendations':
        return 'Financial Actions & Insights';
      case '/insights':
        return 'Financial Insights & Forecasting';
      case '/investigator':
        return 'Ask your ledger';
      case '/alerts':
        return 'Review alerts';
      case '/settings':
        return 'Workspace Settings';
      default:
        return 'FinSentry AI';
    }
  };

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#11150f] text-white font-sans">
      {/* Desktop Persistent Sidebar */}
      <Sidebar
        unreadAlertsCount={unreadCount}
        className="hidden md:flex"
      />

      {/* Mobile Drawer Sidebar */}
      {isMobileSidebarOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-black/80 backdrop-blur-xs"
            onClick={() => setIsMobileSidebarOpen(false)}
          />
          <Sidebar
            unreadAlertsCount={unreadCount}
            onCloseMobile={() => setIsMobileSidebarOpen(false)}
            className="relative z-10 w-72"
          />
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col h-full overflow-hidden min-w-0 bg-[#11150f]">
        <TopNavbar
          title={getPageTitle(location.pathname)}
          unreadAlertsCount={unreadCount}
          onOpenAlerts={() => setIsAlertDrawerOpen(true)}
          onOpenMobileSidebar={() => setIsMobileSidebarOpen(true)}
        />

        <main className="flex-1 overflow-y-auto p-4 sm:p-6 lg:p-8 bg-[#11150f]">
          <div className="max-w-7xl mx-auto space-y-6">
            {location.pathname === '/' && (
              <section className="rounded-xl border border-[#d5dcad]/20 bg-[#20271a] p-4 sm:p-5" aria-label="How to use FinSentry">
                <h2 className="text-base font-semibold text-[#e4eabf]">Understand your spending, one review at a time</h2>
                <p className="mt-2 text-sm leading-relaxed text-white/80">Review transactions, check recurring charges and investigate unusual entries before acting on any estimate or alert.</p>
                <p className="mt-2 text-xs leading-relaxed text-white/65">Academic prototype. Use synthetic data on shared demonstrations; alerts are not fraud findings or financial advice.</p>
              </section>
            )}
            <Outlet />
          </div>
        </main>
      </div>

      {/* Alert Drawer Component */}
      <AlertDrawer
        isOpen={isAlertDrawerOpen}
        onClose={() => setIsAlertDrawerOpen(false)}
        alerts={alerts}
        onAlertUpdated={fetchAlerts}
      />
    </div>
  );
};
