import { Link, useLocation } from 'react-router-dom';
import { motion } from 'framer-motion';
import { cn } from '@/lib/utils';
import { Layout, Map, BarChart2, Settings, User, Code, Eye, Users, Briefcase, Brain } from 'lucide-react';
import { useAuth } from '@/contexts/AuthContext';

const getSidebarLinks = (isMentor) => {
  if (isMentor) {
    return [
      { icon: Briefcase, label: 'Mentor Studio', path: '/mentor/dashboard' },
      { icon: User, label: 'Profile', href: '/profile' },
      { icon: Settings, label: 'Settings', href: '/settings' },
    ];
  }

  return [
    { icon: Layout, label: 'Dashboard', path: '/dashboard' },
    { icon: Map, label: 'My Roadmap', path: '/roadmap' },
    { icon: BarChart2, label: 'Progress', path: '/progress' },
    { icon: Brain, label: 'Brain Map', path: '/cognitive' },
    { icon: Code, label: 'Practice Lab', path: '/practice-lab' },
    { icon: Eye, label: 'Study Room', path: '/study-room' },
    { icon: Users, label: 'Mentor Connect', path: '/mentor-connect' },
    { icon: User, label: 'Profile', href: '/profile' },
    { icon: Settings, label: 'Settings', href: '/settings' },
  ];
};

export function DashboardLayout({ children }) {
  const location = useLocation();
  const { user } = useAuth();

  const sidebarLinks = getSidebarLinks(user?.isMentor);
  const mobileLinks = sidebarLinks.filter((link) => link.path || link.href);

  return (
    <div className="landing-theme flex h-screen overflow-hidden bg-background">
      <aside className="hidden h-full w-64 shrink-0 flex-col border-r border-border bg-sidebar-background lg:flex">
        <div className="sticky top-0 z-10 border-b border-border bg-sidebar-background p-6">
          <Link to="/" className="group flex items-center gap-3">
            <motion.div
              className="flex h-10 w-10 items-center justify-center bg-primary"
              whileHover={{ rotate: -6, scale: 1.05 }}
              transition={{ type: 'spring', stiffness: 260, damping: 18 }}
            >
              <span className="font-heading text-sm font-bold text-primary-foreground">SM</span>
            </motion.div>
            <div>
              <span className="font-heading text-xl font-bold tracking-tight">SkillMeter</span>
              <p className="text-xs uppercase tracking-[0.18em] text-muted-foreground">Live Dashboard</p>
            </div>
          </Link>
        </div>

        <nav className="no-scrollbar flex-1 space-y-2 overflow-y-auto p-4">
          {sidebarLinks.map((link, index) => {
            const path = link.path || link.href;
            const isActive = location.pathname === path;

            return (
              <Link
                key={path}
                to={path}
                className={cn(
                  'group relative flex items-center gap-3 overflow-hidden border-2 px-4 py-3 text-sm font-medium transition-all rounded-none',
                  isActive
                    ? 'border-black text-white shadow-[4px_4px_0px_0px_#000]'
                    : 'border-transparent text-muted-foreground hover:border-black hover:bg-white hover:text-black hover:shadow-[4px_4px_0px_0px_#000]'
                )}
              >
                {isActive && (
                  <motion.div
                    layoutId="sidebar-active-pill"
                    className="absolute inset-0 bg-primary"
                    transition={{ type: 'spring', stiffness: 260, damping: 26 }}
                  />
                )}
                <motion.div
                  className={cn(
                    'absolute left-0 top-2 bottom-2 w-1 origin-center',
                    isActive ? 'bg-secondary' : 'bg-transparent group-hover:bg-primary/40'
                  )}
                  initial={false}
                  animate={{ scaleY: isActive ? 1 : 0.5 }}
                  transition={{ duration: 0.2 }}
                />
                <motion.div
                  className="relative z-10"
                  whileHover={{ x: 2, rotate: index % 2 === 0 ? -4 : 4, scale: 1.08 }}
                  transition={{ type: 'spring', stiffness: 280, damping: 16 }}
                >
                  <link.icon className={cn('h-4 w-4 shrink-0', isActive ? 'text-white' : 'text-current')} />
                </motion.div>
                <span className="relative z-10">{link.label}</span>
                {!isActive && (
                  <motion.div
                    className="pointer-events-none absolute inset-y-0 -left-10 w-8 bg-primary/10"
                    animate={{ x: ['0%', '560%'] }}
                    transition={{ duration: 3.4 + index * 0.15, repeat: Infinity, ease: 'linear', repeatDelay: 2 }}
                  />
                )}
              </Link>
            );
          })}
        </nav>
      </aside>

      <main className="dashboard-shell flex-1 overflow-y-auto bg-background/50 pb-24 lg:pb-0">
        <div className="mx-auto max-w-7xl px-4 py-6 lg:px-6 lg:py-8">
          {children}
        </div>
      </main>

      <nav className="fixed bottom-0 left-0 right-0 z-50 border-t border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 lg:hidden">
        <div className="no-scrollbar flex items-stretch gap-1 overflow-x-auto px-2 py-2">
          {mobileLinks.map((link) => {
            const path = link.path || link.href;
            const isActive = location.pathname === path;

            return (
              <Link
                key={path}
                to={path}
                className={cn(
                  'flex min-w-[84px] shrink-0 flex-col items-center gap-1 rounded-lg px-3 py-2 text-center transition-colors',
                  isActive ? 'text-primary' : 'text-muted-foreground'
                )}
              >
                <link.icon className="h-5 w-5" />
                <span className="text-xs leading-tight">{link.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>
    </div>
  );
}
