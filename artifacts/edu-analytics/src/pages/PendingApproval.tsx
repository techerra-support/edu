import { useAuth } from "@/hooks/use-auth";
import { Clock, LogOut } from "lucide-react";

export default function PendingApproval() {
  const { logout } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white rounded-2xl p-8 shadow-xl shadow-slate-200/50 border border-slate-100 text-center">
        <div className="w-16 h-16 bg-amber-100 text-amber-600 rounded-full flex items-center justify-center mx-auto mb-6">
          <Clock className="w-8 h-8" />
        </div>
        <h1 className="text-2xl font-bold text-slate-900 mb-3">Account Pending Approval</h1>
        <p className="text-slate-600 mb-8 leading-relaxed">
          Your teacher account has been created and is currently awaiting administrator approval. 
          You will be able to access the dashboard once your account is activated.
        </p>
        <button
          onClick={logout}
          className="inline-flex items-center justify-center gap-2 px-6 py-3 bg-slate-100 text-slate-700 font-semibold rounded-xl hover:bg-slate-200 transition-colors"
        >
          <LogOut className="w-4 h-4" />
          Log Out
        </button>
      </div>
    </div>
  );
}
