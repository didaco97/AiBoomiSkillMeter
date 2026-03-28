import { Link, useLocation } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { Layout, Map, BookOpen, BarChart2, Bell, Settings, User, ChevronLeft, ChevronRight, LogOut, Code, Eye, Users, Briefcase } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useState } from 'react';
import { motion } from 'framer-motion';
import { useAuth } from '@/contexts/AuthContext';
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar';

const getSidebarLinks = (isMentor) => {
  // Mentors see ONLY Mentor Studio and basic settings
  if (isMentor) {
    return [
      { icon: Briefcase, label: 'Mentor Studio', path: '/mentor/dashboard' },
      { icon: User, label: 'Profile', href: '/profile' },
      { icon: Settings, label: 'Settings', href: '/settings' },
    ];
  }

  // Students see learning-focused pages
  return [
    { icon: Layout, label: 'Dashboard', path: '/dashboard' },
    { icon: Map, label: 'My Roadmap', path: '/roadmap' },
    { icon: BarChart2, label: 'Progress', path: '/progress' },
    { icon: Code, label: 'Practice Lab', path: '/practice-lab' },
    { icon: Eye, label: 'Study Room', path: '/study-room' },
    { icon: Users, label: 'Mentor Connect', path: '/mentor-connect' },
    { icon: User, label: 'Profile', href: '/profile' },
    { icon: Settings, label: 'Settings', href: '/settings' },
  ];
};

export function DashboardLayout({ children }) {
  const location = useLocation();
  const { user, logout } = useAuth();

  // Get sidebar links based on mentor status
  const sidebarLinks = getSidebarLinks(user?.isMentor);

  return (<div className="h-screen overflow-hidden flex bg-background landing-theme">
    {/* Sidebar - Desktop */}
    <aside className="hidden lg:flex flex-col border-r border-border bg-sidebar-background w-64 h-full shrink-0">
      {/* Logo Section */}
      <div className="p-6 border-b border-border sticky top-0 bg-sidebar-background z-10">
        <Link to="/" className="flex items-center gap-3">
          <div className="w-8 h-8 bg-primary flex items-center justify-center">
            <span className="font-heading font-bold text-primary-foreground text-sm">SM</span>
          </div>
          <span className="font-heading font-bold text-xl tracking-tight">SkillMeter</span>
        </Link>
      </div>

      <nav className="flex-1 p-4 space-y-1 overflow-y-auto no-scrollbar">
        {sidebarLinks.map((link) => {
          const path = link.path || link.href;
          const isActive = location.pathname === path;
          return (
            <Link
              key={path}
              to={path}
              className={cn(
                'flex items-center gap-3 px-4 py-3 text-sm font-medium transition-all border-2 rounded-none',
                isActive
                  ? 'bg-primary text-white border-black shadow-[4px_4px_0px_0px_#000] -translate-y-[1px] -translate-x-[1px]' // Active: Blue Background, White Text
                  : 'text-muted-foreground border-transparent hover:text-black hover:border-black hover:shadow-[4px_4px_0px_0px_#000] hover:-translate-y-[1px] hover:-translate-x-[1px] hover:bg-white' // Hover: Border, Shadow, Move
              )}
            >
              <link.icon className={cn("h-4 w-4 shrink-0", isActive ? "text-white" : "text-current")} />
              <span>{link.label}</span>
            </Link>
          );
        })}
      </nav>

    </aside>

    {/* Main Content */}
    <main className="flex-1 h-full overflow-y-auto bg-background/50">
      <div className="container mx-auto py-6 lg:py-8 max-w-7xl">
        {children}
      </div>
    </main>

    {/* Mobile Bottom Navigation */}
    <nav className="lg:hidden fixed bottom-0 left-0 right-0 border-t border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 z-50">
      <div className="flex items-center justify-around py-2">
        {sidebarLinks.slice(0, 5).map((link) => {
          const path = link.path || link.href;
          const isActive = location.pathname === path;
          return (<Link key={path} to={path} className={cn('flex flex-col items-center gap-1 px-3 py-2 rounded-lg transition-colors', isActive
            ? 'text-primary'
            : 'text-muted-foreground')}>
            <link.icon className="h-5 w-5" />
            <span className="text-xs">{link.label}</span>
          </Link>);
        })}
      </div>
    </nav>
  </div>
  );
}
