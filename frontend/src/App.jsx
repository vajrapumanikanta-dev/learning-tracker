import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext.jsx'
import { useAuth } from './auth/useAuth.js'
import AppLayout from './components/AppLayout.jsx'
import { LoadingIndicator } from './components/ui.jsx'
import { navigationGroups } from './data/navigation.js'
import LoginPage, {
  AuthenticationUnavailable,
  AuthLoadingPage,
} from './pages/LoginPage.jsx'
import DashboardPage from './pages/DashboardPage.jsx'
import { PhaseDetailsPage, RoadmapPage } from './pages/RoadmapPages.jsx'
import { SubjectDetailsPage, SubjectsPage } from './pages/SubjectPages.jsx'
import { TopicDetailsPage, TopicsPage } from './pages/TopicPages.jsx'
import {
  DailyStudyPage,
  StudyHistoryPage,
  StudySessionDetailsPage,
} from './pages/StudySessionsPages.jsx'
import {
  AssignmentsPage,
  AssignmentDetailsPage,
  RevisionsPage,
  RevisionDetailsPage,
} from './pages/Stage9WorkPages.jsx'
import CalendarPage from './pages/Stage9CalendarPage.jsx'
import PlaceholderPage from './pages/PlaceholderPage.jsx'

const AnalyticsPage = lazy(() => import('./pages/Stage9AnalyticsPage.jsx'))

const learningPaths = new Set([
  '/roadmap',
  '/subjects',
  '/topics',
  '/daily-tracker',
  '/study-history',
  '/assignments',
  '/revisions',
  '/calendar',
  '/analytics',
])
const placeholderItems = navigationGroups
  .flatMap((group) => group.items)
  .filter((item) => item.path !== '/' && !learningPaths.has(item.path))

function AuthenticatedRoutes() {
  const { status, checkSession } = useAuth()

  if (status === 'checking') return <AuthLoadingPage />
  if (status === 'unavailable') {
    return <AuthenticationUnavailable onRetry={checkSession} />
  }
  if (status === 'unauthenticated') return <LoginPage />

  return (
    <Routes>
      <Route path="/" element={<AppLayout />}>
        <Route index element={<DashboardPage />} />
        <Route path="roadmap" element={<RoadmapPage />} />
        <Route path="phases/:phaseId" element={<PhaseDetailsPage />} />
        <Route path="subjects" element={<SubjectsPage />} />
        <Route path="subjects/:subjectId" element={<SubjectDetailsPage />} />
        <Route path="topics" element={<TopicsPage />} />
        <Route path="topics/:topicId" element={<TopicDetailsPage />} />
        <Route path="daily-tracker" element={<DailyStudyPage />} />
        <Route path="study-history" element={<StudyHistoryPage />} />
        <Route path="study-history/:sessionId" element={<StudySessionDetailsPage />} />
        <Route path="assignments" element={<AssignmentsPage />} />
        <Route path="assignments/:assignmentId" element={<AssignmentDetailsPage />} />
        <Route path="revisions" element={<RevisionsPage />} />
        <Route path="revisions/:revisionId" element={<RevisionDetailsPage />} />
        <Route path="calendar" element={<CalendarPage />} />
        <Route
          path="analytics"
          element={
            <Suspense fallback={<LoadingIndicator label="Loading analytics" />}>
              <AnalyticsPage />
            </Suspense>
          }
        />
        {placeholderItems.map((item) => (
          <Route
            key={item.path}
            path={item.path.slice(1)}
            element={<PlaceholderPage item={item} />}
          />
        ))}
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AuthenticatedRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
