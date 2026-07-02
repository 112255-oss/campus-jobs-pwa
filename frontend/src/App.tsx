import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { useEffect } from 'react';
import { useAppStore } from './stores/appStore';
import BottomNav from './components/BottomNav';
import JobListPage from './pages/JobListPage';
import JobDetailPage from './pages/JobDetailPage';
import FilterSettingsPage from './pages/FilterSettingsPage';
import PushSetupPage from './pages/PushSetupPage';
import DeadlinePage from './pages/DeadlinePage';

export default function App() {
  const darkMode = useAppStore((s) => s.darkMode);

  // 初始化暗色模式
  useEffect(() => {
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    if (prefersDark && !darkMode) {
      useAppStore.getState().toggleDarkMode();
    }
  }, []);

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 safe-top">
        <main className="pb-20 safe-bottom max-w-lg mx-auto">
          <Routes>
            <Route path="/" element={<JobListPage />} />
            <Route path="/job/:id" element={<JobDetailPage />} />
            <Route path="/filters" element={<FilterSettingsPage />} />
            <Route path="/setup-push" element={<PushSetupPage />} />
            <Route path="/deadlines" element={<DeadlinePage />} />
          </Routes>
        </main>
        <BottomNav />
      </div>
    </BrowserRouter>
  );
}
