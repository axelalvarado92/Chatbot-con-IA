import { Navigate, Route, Routes } from 'react-router-dom';

import './App.css';

import LoginPage from './features/auth/pages/LoginPage';

import DashboardLayout from './features/dashboard/components/DashboardLayout';
import DashboardPage from './features/dashboard/pages/DashboardPage';
import AssistantsPage from './features/dashboard/pages/AssistantsPage';
import ConversationsPage from './features/dashboard/pages/ConversationsPage';
import LeadsPage from './features/dashboard/pages/LeadsPage';
import SettingsPage from './features/dashboard/pages/SettingsPage';
import PlaygroundPage from './features/dashboard/pages/PlaygroundPage';

import ProtectedRoute from './routes/ProtectedRoute';

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/dashboard" element={<DashboardLayout />}>
          <Route index element={<DashboardPage />} />
          <Route path="assistants" element={<AssistantsPage />} />
          <Route path="conversations" element={<ConversationsPage />} />
          <Route path="leads" element={<LeadsPage />} />
          <Route path="playground" element={<PlaygroundPage />} />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

export default App;