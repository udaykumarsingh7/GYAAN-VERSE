import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  BookOpen,
  CalendarDays,
  FileText,
  HelpCircle,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareText,
  User,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, badge: 'M2' },
  { to: '/documents', label: 'My Documents', icon: FileText, badge: 'M3' },
  { to: '/assistant', label: 'AI Study Assistant', icon: MessageSquareText, badge: 'M5' },
  { to: '/summaries', label: 'Summaries', icon: BookOpen, badge: 'M4' },
  { to: '/flashcards', label: 'Flashcards', icon: Layers, badge: 'M4' },
  { to: '/quizzes', label: 'Quiz & Assessments', icon: HelpCircle, badge: 'M6' },
  { to: '/planner', label: 'Study Planner', icon: CalendarDays, badge: 'M7' },
  { to: '/analytics', label: 'Learning Analytics', icon: BarChart3, badge: 'M8' },
  { to: '/profile', label: 'Profile & Settings', icon: User, badge: null },
];

function GyaanVerseLogo() {
  return (
    <svg
      viewBox="0 0 40 40"
      className="h-9 w-9 shrink-0 drop-shadow-sm"
      aria-hidden="true"
    >
      {/* Warm open book base */}
      <path
        d="M5 29c4.8-2.2 10.2-2.2 15 0 4.8-2.2 10.2-2.2 15 0v4.2c-4.8-2-10.2-2-15 0-4.8-2-10.2-2-15 0V29z"
        fill="#C95D3B"
      />
      <path
        d="M6.5 26.5c4.3-1.9 9.2-1.9 13.5 0 4.3-1.9 9.2-1.9 13.5 0v2.6c-4.3-1.8-9.2-1.8-13.5 0-4.3-1.8-9.2-1.8-13.5 0v-2.6z"
        fill="#F7F3EA"
      />
      {/* Globe rising above book */}
      <circle cx="20" cy="15.5" r="8.5" fill="#F2E7D5" stroke="#D99B38" strokeWidth="1.3" />
      <path
        d="M15.5 11.5c1.6-.6 3.5.3 4.2 1.8.6 1.2-.5 2.4-1.8 2.6-1.4.2-2.7 1.3-2.9 2.7-.2 1.1.4 2 1.3 2.5"
        fill="none"
        stroke="#C95D3B"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
      <path
        d="M22.5 10.5c1.4.9 2.4 2.5 2.1 4.2-.3 1.5-1.7 2-2.6 3-.8.9-.6 2.1.3 2.9"
        fill="none"
        stroke="#2B5B4B"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
      {/* Orbital accent */}
      <ellipse
        cx="20"
        cy="15.5"
        rx="12.5"
        ry="4.2"
        transform="rotate(-18 20 15.5)"
        fill="none"
        stroke="#D99B38"
        strokeWidth="1.1"
        strokeOpacity="0.85"
      />
    </svg>
  );
}

export default function AppShell({ title, subtitle, children }) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { user, profile, logout } = useAuth();
  const navigate = useNavigate();

  const displayName = profile?.full_name || user?.displayName || user?.email || 'Student';

  async function handleLogout() {
    await logout();
    navigate('/login');
  }

  const sidebarContent = (
    <div className="flex h-full flex-col border-r border-[#24473B] bg-[#18332A] text-[#F7F3EA] shadow-[4px_0_24px_rgba(17,37,30,0.18)]">
      <div className="flex h-16 items-center justify-between border-b border-[#24473B] px-5">
        <div className="flex items-center gap-3">
          <GyaanVerseLogo />
          <div>
            <p className="font-serif text-base font-bold tracking-wide leading-none text-[#FCFBF7]">
              GYAAN VERSE
            </p>
            <p className="mt-1 text-[11px] font-medium text-[#A9BEB4]">Learning Platform</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setDrawerOpen(false)}
          className="rounded-lg p-1.5 text-[#B7C9C0] hover:bg-[#24473B] lg:hidden"
          aria-label="Close navigation menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Main navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setDrawerOpen(false)}
              className={({ isActive }) =>
                `btn-tactile flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  isActive
                    ? 'bg-[#C95D3B] text-white shadow-[0_4px_12px_-2px_rgba(201,93,59,0.55),inset_0_1px_0_rgba(255,255,255,0.25)]'
                    : 'text-[#D3E0D9] hover:bg-[#224338] hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span className="flex items-center gap-3">
                    <Icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </span>
                  {item.badge && (
                    <span
                      className={`rounded-md px-1.5 py-0.5 text-[10px] font-semibold ${
                        isActive
                          ? 'bg-white/20 text-white'
                          : 'bg-[#224338] text-[#A9BEB4]'
                      }`}
                    >
                      {item.badge}
                    </span>
                  )}
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-[#24473B] p-3">
        <div className="mb-2 flex items-center gap-3 rounded-xl border border-[#2A5144] bg-[#132A22] px-3 py-2.5 shadow-inner">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[#C95D3B] text-xs font-bold text-white shadow-sm">
            {displayName.slice(0, 1).toUpperCase()}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-[#FCFBF7]">{displayName}</p>
            <p className="truncate text-xs text-[#9FB5AA]">{user?.email}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="btn-tactile flex w-full items-center justify-center gap-2 rounded-xl border border-[#2A5144] bg-[#152E25] px-3 py-2 text-sm font-medium text-[#D3E0D9] transition hover:border-rose-400/40 hover:bg-rose-950/50 hover:text-rose-200"
        >
          <LogOut className="h-4 w-4" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F7F3EA]">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block lg:sticky lg:top-0 lg:h-screen">
        {sidebarContent}
      </aside>

      {/* Mobile slide-over drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-40 flex lg:hidden">
          <div
            className="fixed inset-0 bg-[#11251E]/55 backdrop-blur-sm"
            onClick={() => setDrawerOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-50 w-72 max-w-[85vw]">{sidebarContent}</aside>
        </div>
      )}

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-[#E8E0D2] bg-[#FCFBF7]/95 px-4 backdrop-blur sm:px-6 lg:px-8">
          <button
            type="button"
            onClick={() => setDrawerOpen(true)}
            className="rounded-lg p-2 text-[#3C4540] hover:bg-[#EFE8DB] lg:hidden"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="min-w-0 flex-1">
            <h1 className="truncate font-serif text-lg font-bold text-[#1E2421]">{title}</h1>
            {subtitle && <p className="truncate text-xs text-[#646E68]">{subtitle}</p>}
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
