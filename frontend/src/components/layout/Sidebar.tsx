import {
  Activity,
  BarChart3,
  Dumbbell,
  Heart,
  Home,
  Moon,
  PersonStanding,
  Upload,
  Zap,
  Brain,
  TrendingUp,
} from 'lucide-react';
import { NavLink } from 'react-router-dom';

const links = [
  { to: '/', icon: Home, label: 'Dashboard' },
  { to: '/upload', icon: Upload, label: 'Upload' },
  { to: '/body-comp', icon: PersonStanding, label: 'Body Comp' },
  { to: '/strength', icon: Dumbbell, label: 'Strength' },
  { to: '/recovery', icon: Heart, label: 'Recovery' },
  { to: '/sleep', icon: Moon, label: 'Sleep' },
  { to: '/training', icon: Zap, label: 'Training Load' },
  { to: '/running', icon: Activity, label: 'Running' },
  { to: '/wellness', icon: Brain, label: 'Wellness' },
  { to: '/recomp', icon: TrendingUp, label: 'Recomp' },
  { to: '/correlations', icon: BarChart3, label: 'Correlations' },
];

export default function Sidebar() {
  return (
    <aside className="fixed left-0 top-0 bottom-0 w-56 flex flex-col border-r"
      style={{ background: 'var(--panel)', borderColor: 'var(--border)' }}>
      <div className="px-4 py-5 text-lg font-bold tracking-tight" style={{ color: 'var(--accent)' }}>
        Health Dashboard
      </div>
      <nav className="flex-1 overflow-y-auto px-2 space-y-0.5">
        {links.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                isActive ? 'font-semibold' : 'opacity-70 hover:opacity-100'
              }`
            }
            style={({ isActive }) => ({
              background: isActive ? 'var(--card)' : 'transparent',
              color: isActive ? 'var(--accent)' : 'var(--text)',
            })}
          >
            <Icon size={16} />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="px-4 py-3 text-xs opacity-40">v1.0.0</div>
    </aside>
  );
}
