import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Receipt,
  Repeat,
  ShieldAlert,
  Copy,
  TrendingUp,
  Lightbulb,
  Bot,
  Bell,
  Settings,
  ShieldCheck,
  X,
  ChevronRight,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface SidebarProps {
  unreadAlertsCount?: number;
  onCloseMobile?: () => void;
  className?: string;
}

export const Sidebar: React.FC<SidebarProps> = ({
  unreadAlertsCount = 0,
  onCloseMobile,
  className,
}) => {
  const navSections = [
    {
      title: 'OVERVIEW',
      items: [
        { name: 'Overview', path: '/', icon: LayoutDashboard },
      ],
    },
    {
      title: 'REVIEW YOUR LEDGER',
      items: [
        { name: 'Transactions', path: '/transactions', icon: Receipt },
        { name: 'Subscriptions', path: '/subscriptions', icon: Repeat },
        {
          name: 'Unusual spending',
          path: '/anomalies',
          icon: ShieldAlert,
          badge: unreadAlertsCount > 0 ? `${unreadAlertsCount}` : undefined,
          badgeColor: 'rose',
        },
        { name: 'Possible duplicates', path: '/duplicates', icon: Copy },
      ],
    },
    {
      title: 'EXPLORE & PLAN',
      items: [
        { name: 'Cash-flow forecast', path: '/forecasting', icon: TrendingUp },
        { name: 'Recommendations', path: '/recommendations', icon: Lightbulb },
        {
          name: 'Ask your ledger',
          path: '/investigator',
          icon: Bot,
          badge: 'AI',
          badgeColor: 'lime',
        },
        {
          name: 'Review alerts',
          path: '/alerts',
          icon: Bell,
          badge: unreadAlertsCount > 0 ? `${unreadAlertsCount}` : undefined,
          badgeColor: 'rose',
        },
      ],
    },
    {
      title: 'PREFERENCES',
      items: [
        { name: 'Settings', path: '/settings', icon: Settings },
      ],
    },
  ];

  return (
    <aside
      className={cn(
        'w-64 bg-[#181c16] text-white flex flex-col h-screen border-r border-white/[0.08] shrink-0 select-none transition-all duration-300 z-30',
        className
      )}
    >
      {/* Brand Header */}
      <div className="p-5 border-b border-white/[0.06] flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-xl bg-[#d5dcad] flex items-center justify-center text-black font-extrabold">
            <ShieldCheck className="w-5 h-5 text-black stroke-[2.5]" />
          </div>
          <div>
            <div className="font-extrabold text-base tracking-tight text-white flex items-center gap-1.5">
              <span>FinSentry</span>
              <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#E8FF1F]/10 border border-[#E8FF1F]/30 text-[#E8FF1F] uppercase font-bold">
                AI
              </span>
            </div>
            <p className="text-[10px] text-white/65 font-mono tracking-wider uppercase">
              Financial Intelligence
            </p>
          </div>
        </div>

        {onCloseMobile && (
          <button
            onClick={onCloseMobile}
            aria-label="Close navigation"
            className="md:hidden p-1.5 rounded-lg text-white/50 hover:text-white hover:bg-white/10"
          >
            <X className="w-5 h-5" />
          </button>
        )}
      </div>

      {/* Navigation Sections */}
      <nav className="flex-1 p-3 space-y-5 overflow-y-auto" aria-label="Ledger navigation">
        {navSections.map((section, sIdx) => (
          <div key={sIdx} className="space-y-1">
            <div className="px-3 py-1 text-[10px] font-bold tracking-wider text-white/60 uppercase font-mono">
              {section.title}
            </div>
            {section.items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  onClick={onCloseMobile}
                  className={({ isActive }) =>
                    cn(
                      'group flex items-center justify-between px-3 py-2 rounded-lg text-sm font-medium transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#d5dcad]',
                      isActive
                        ? 'bg-[#d5dcad]/15 text-[#e4eabf] border border-[#d5dcad]/30'
                        : 'text-white/80 hover:text-white hover:bg-white/[0.04]'
                    )
                  }
                >
                  <div className="flex items-center gap-3">
                    <Icon className="w-4 h-4 shrink-0" />
                    <span>{item.name}</span>
                  </div>

                  <div className="flex items-center gap-1.5">
                    {item.badge && (
                      <span
                        className={cn(
                          'text-[9px] px-1.5 py-0.5 rounded-full font-mono font-bold border',
                          item.badgeColor === 'lime'
                            ? 'bg-[#E8FF1F]/10 text-[#E8FF1F] border-[#E8FF1F]/30'
                            : 'bg-rose-500/20 text-rose-300 border-rose-500/30'
                        )}
                      >
                        {item.badge}
                      </span>
                    )}
                  </div>
                </NavLink>
              );
            })}
          </div>
        ))}
      </nav>

      {/* User / Workspace Footer */}
      <div className="p-4 border-t border-white/[0.06] bg-[#181c16] flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-full bg-[#d5dcad] flex items-center justify-center text-black font-extrabold text-xs">
            FS
          </div>
          <div className="overflow-hidden">
            <p className="text-xs font-bold text-white truncate">Demo workspace</p>
            <p className="text-[10px] text-white/40 font-mono">INR ledger • review only</p>
          </div>
        </div>
        <span className="text-[10px] text-white/65">Prototype</span>
      </div>
    </aside>
  );
};
