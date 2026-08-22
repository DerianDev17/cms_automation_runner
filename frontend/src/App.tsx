import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/layout/Layout';
import Dashboard from './pages/Dashboard';
import FlowsPage from './pages/FlowsPage';
import ModulesPage from './pages/ModulesPage';
import ModuleRunnerPage from './pages/ModuleRunnerPage';
import ExcelRunnerPage from './pages/ExcelRunnerPage';
import HistoryPage from './pages/HistoryPage';
import EvidencePage from './pages/EvidencePage';
import ValidationsPage from './pages/ValidationsPage';
import AutomationAssistantPage from './pages/AutomationAssistantPage';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="flows" element={<FlowsPage />} />
          <Route path="flows/:flowId" element={<FlowsPage />} />
          <Route path="modules" element={<ModulesPage />} />
          <Route path="modules/:moduleCode" element={<ModuleRunnerPage />} />
          <Route path="excel" element={<ExcelRunnerPage />} />
          <Route path="history" element={<HistoryPage />} />
          <Route path="evidence" element={<EvidencePage />} />
          <Route path="validations" element={<ValidationsPage />} />
          <Route path="assistant" element={<AutomationAssistantPage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
