import { useAuth } from "@/hooks/use-auth";
import StudentDashboard from "@/components/StudentDashboard";
import TeacherDashboard from "@/components/TeacherDashboard";
import AdminDashboard from "@/components/AdminDashboard";
import PendingApproval from "./PendingApproval";

export default function Dashboard() {
  const { user } = useAuth();

  if (!user) return null;

  if (user.status === "pending") {
    return <PendingApproval />;
  }

  return (
    <div className="space-y-6">
      <header className="mb-8">
        <h1 className="text-3xl font-bold text-slate-900">
          Welcome back, {user.name.split(' ')[0]}
        </h1>
        <p className="text-slate-500 mt-1">
          Here is your personalized {user.role} overview.
        </p>
      </header>

      {user.role === "student" && <StudentDashboard />}
      {user.role === "teacher" && <TeacherDashboard />}
      {user.role === "admin" && <AdminDashboard />}
    </div>
  );
}
