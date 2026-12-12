// All pages of the website and who may open them.
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { homeFor, useAuth } from './auth/AuthContext'
import { Spinner } from './components/ui'
import Layout from './components/Layout'
import Landing from './pages/Landing'
import Invite from './pages/Invite'
import Login from './pages/auth/Login'
import Register from './pages/auth/Register'
import Verify from './pages/auth/Verify'
import Discover from './pages/volunteer/Discover'
import FormDetail from './pages/volunteer/FormDetail'
import Activity from './pages/volunteer/Activity'
import Groups from './pages/groups/Groups'
import GroupDetail from './pages/groups/GroupDetail'
import Profile from './pages/account/Profile'
import Notifications from './pages/account/Notifications'
import OrgHome from './pages/org/OrgHome'
import OrgShell from './pages/org/OrgShell'
import OrgOverview from './pages/org/OrgOverview'
import OrgForms from './pages/org/OrgForms'
import OrgGroups from './pages/org/OrgGroups'
import OrgMembers from './pages/org/OrgMembers'
import FormEditor from './pages/org/FormEditor'
import FormReview from './pages/org/FormReview'
import Admin from './pages/admin/Admin'

// Only for logged-in + Telegram-verified users (FR-09). `type` limits a page to volunteers or organizations.
function RequireAuth({ children, type }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <Spinner />
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(location.pathname)}`} replace />
  if (!user.is_verified && !user.is_platform_admin) return <Navigate to="/verify" replace />
  if (type && user.account_type !== type && !user.is_platform_admin) return <Navigate to={homeFor(user)} replace />
  return children
}

function Home() {
  const { user, loading } = useAuth()
  if (loading) return <Spinner />
  return user ? <Navigate to={homeFor(user)} replace /> : <Landing />
}

const volunteer = (page) => <RequireAuth type="volunteer">{page}</RequireAuth>
const member = (page) => <RequireAuth>{page}</RequireAuth>

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {/* public */}
        <Route index element={<Home />} />
        <Route path="login" element={<Login />} />
        <Route path="register" element={<Register />} />
        <Route path="verify" element={<Verify />} />
        <Route path="invite/:token" element={<Invite />} />

        {/* volunteers */}
        <Route path="discover" element={volunteer(<Discover />)} />
        <Route path="activity" element={volunteer(<Activity />)} />

        {/* everyone who is logged in */}
        <Route path="forms/:id" element={member(<FormDetail />)} />
        <Route path="groups" element={member(<Groups />)} />
        <Route path="groups/:id" element={member(<GroupDetail />)} />
        <Route path="profile" element={member(<Profile />)} />
        <Route path="notifications" element={member(<Notifications />)} />
        <Route path="admin" element={member(<Admin />)} />

        {/* organizations */}
        <Route path="org" element={<RequireAuth type="organization"><OrgHome /></RequireAuth>} />
        <Route path="org/:orgId" element={<RequireAuth type="organization"><OrgShell /></RequireAuth>}>
          <Route index element={<OrgOverview />} />
          <Route path="forms" element={<OrgForms />} />
          <Route path="forms/new" element={<FormEditor />} />
          <Route path="forms/:formId" element={<FormReview />} />
          <Route path="forms/:formId/edit" element={<FormEditor />} />
          <Route path="groups" element={<OrgGroups />} />
          <Route path="members" element={<OrgMembers />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
