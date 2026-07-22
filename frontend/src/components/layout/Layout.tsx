import { Outlet } from 'react-router-dom';
import Sidebar from './Sidebar';

export default function Layout() {
  return (
    <div className="min-h-screen flex">
      <Sidebar />
      <main className="ml-56 flex-1 p-8 min-h-screen">
        <Outlet />
      </main>
    </div>
  );
}
