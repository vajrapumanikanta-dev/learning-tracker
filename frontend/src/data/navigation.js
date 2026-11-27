import {
  BarChart3,
  BookOpen,
  CalendarCheck2,
  CalendarDays,
  ClipboardCheck,
  FolderKanban,
  History,
  LayoutDashboard,
  Map,
  MessagesSquare,
  RotateCcw,
  Settings2,
  Tags,
} from 'lucide-react'

export const navigationGroups = [
  {
    label: 'Workspace',
    items: [
      { label: 'Dashboard', path: '/', icon: LayoutDashboard },
      { label: 'Learning Roadmap', path: '/roadmap', icon: Map },
    ],
  },
  {
    label: 'Learning',
    items: [
      { label: 'Subjects', path: '/subjects', icon: BookOpen },
      { label: 'Topics', path: '/topics', icon: Tags },
      { label: 'Daily Tracker', path: '/daily-tracker', icon: CalendarCheck2 },
      { label: 'Study History', path: '/study-history', icon: History },
    ],
  },
  {
    label: 'Your work',
    items: [
      { label: 'Assignments', path: '/assignments', icon: ClipboardCheck },
      { label: 'Projects', path: '/projects', icon: FolderKanban },
      { label: 'Revisions', path: '/revisions', icon: RotateCcw },
      {
        label: 'Interview Preparation',
        path: '/interview-preparation',
        icon: MessagesSquare,
      },
    ],
  },
  {
    label: 'Insights',
    items: [
      { label: 'Analytics', path: '/analytics', icon: BarChart3 },
      { label: 'Calendar', path: '/calendar', icon: CalendarDays },
    ],
  },
  {
    label: 'Preferences',
    items: [{ label: 'Settings', path: '/settings', icon: Settings2 }],
  },
]

export const navigationItems = navigationGroups.flatMap((group) => group.items)
