import { useState } from 'react';
import { useAuth } from '@/hooks/use-auth';
import { useAnalytics } from '@/hooks/use-analytics';
import { DataLoader } from '@/components/DataLoader';
import { StudentDashboard } from '@/components/StudentDashboard';
import { LecturerDashboard } from '@/components/LecturerDashboard';
import { AdminDashboard } from '@/components/AdminDashboard';
import { Button } from '@/components/ui/button';
import { LogOut, LayoutDashboard, Database, RefreshCw, Layers } from 'lucide-react';
import { cn } from '@/lib/utils';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';

export default function Dashboard() {
  const { user, logout } = useAuth();
  const { data, clearData } = useAnalytics();
  const [activeTab, setActiveTab] = useState<string>('view');

  if (!user) return null; // Guarded by App.tsx

  // Override role for demo purposes or let users explore different views if allowed
  // In a real app we'd strictly enforce based on user.role
  const [viewRole, setViewRole] = useState<string>(user.role);

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Sidebar */}
      <div className="w-64 bg-white border-r border-slate-200 flex-shrink-0 hidden md:flex flex-col">
        <div className="h-16 flex items-center px-6 border-b border-slate-100">
          <div className="flex items-center gap-2">
            <img src={`${import.meta.env.BASE_URL}images/logo-icon.png`} alt="Logo" className="w-8 h-8 rounded-lg" />
            <span className="font-display font-bold text-lg text-slate-900 tracking-tight">EduAnalytics</span>
          </div>
        </div>
        
        <div className="p-4 flex-1 space-y-1">
          <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider mb-4 px-2 mt-4">Navigation</div>
          
          <button 
            onClick={() => setActiveTab('view')}
            className={cn(
              "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors",
              activeTab === 'view' ? "bg-primary text-white shadow-md shadow-primary/20" : "text-slate-600 hover:bg-slate-100"
            )}
          >
            <LayoutDashboard className="w-4 h-4" />
            Dashboards
          </button>
          
          <button 
            onClick={() => setActiveTab('data')}
            className={cn(
              "w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors",
              activeTab === 'data' ? "bg-primary text-white shadow-md shadow-primary/20" : "text-slate-600 hover:bg-slate-100"
            )}
          >
            <Database className="w-4 h-4" />
            Data Source
          </button>
        </div>

        <div className="p-4 border-t border-slate-100">
          <div className="bg-slate-50 rounded-xl p-4 mb-4 border border-slate-200">
            <p className="text-xs text-slate-500 font-medium">Logged in as</p>
            <p className="text-sm font-semibold text-slate-900 truncate" title={user.email}>{user.email}</p>
            <p className="text-xs font-medium text-primary mt-1 uppercase tracking-widest">{user.role}</p>
          </div>
          <Button variant="outline" className="w-full justify-start text-red-600 hover:text-red-700 hover:bg-red-50 rounded-xl border-slate-200" onClick={logout}>
            <LogOut className="w-4 h-4 mr-2" />
            Sign out
          </Button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col h-screen overflow-hidden">
        {/* Mobile Header */}
        <div className="md:hidden h-16 bg-white border-b border-slate-200 flex items-center justify-between px-4">
           <div className="flex items-center gap-2">
            <img src={`${import.meta.env.BASE_URL}images/logo-icon.png`} alt="Logo" className="w-8 h-8 rounded-lg" />
            <span className="font-display font-bold text-lg text-slate-900">EduAnalytics</span>
          </div>
          <Button variant="ghost" size="icon" onClick={logout} className="text-red-600">
            <LogOut className="w-5 h-5" />
          </Button>
        </div>

        {/* Topbar for View switching */}
        {activeTab === 'view' && data && (
          <div className="bg-white border-b border-slate-200 px-6 py-4 flex items-center justify-between flex-wrap gap-4 z-10 shadow-sm">
            <div className="flex items-center gap-2">
              <Layers className="w-5 h-5 text-slate-400" />
              <span className="font-medium text-slate-700">Perspective:</span>
            </div>
            <Tabs value={viewRole} onValueChange={setViewRole} className="w-full sm:w-auto">
              <TabsList className="grid grid-cols-3 sm:w-[400px] h-12 rounded-xl bg-slate-100 p-1">
                <TabsTrigger value="student" className="rounded-lg font-medium data-[state=active]:shadow-sm">Student</TabsTrigger>
                <TabsTrigger value="lecturer" className="rounded-lg font-medium data-[state=active]:shadow-sm">Lecturer</TabsTrigger>
                <TabsTrigger value="admin" className="rounded-lg font-medium data-[state=active]:shadow-sm">Admin</TabsTrigger>
              </TabsList>
            </Tabs>
          </div>
        )}

        {/* Scrollable Content Area */}
        <div className="flex-1 overflow-auto p-4 md:p-8">
          <div className="max-w-6xl mx-auto">
            {activeTab === 'data' || !data ? (
              <div className="animate-in fade-in">
                {data && (
                  <div className="mb-6 flex justify-end">
                    <Button variant="outline" onClick={clearData} className="rounded-xl border-slate-300 text-slate-600">
                      <RefreshCw className="w-4 h-4 mr-2" />
                      Clear Current Data
                    </Button>
                  </div>
                )}
                <DataLoader />
              </div>
            ) : (
              <>
                {viewRole === 'student' && <StudentDashboard />}
                {viewRole === 'lecturer' && <LecturerDashboard />}
                {viewRole === 'admin' && <AdminDashboard />}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
