import { useState, useMemo } from 'react';
import { useAnalytics } from '@/hooks/use-analytics';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { AlertTriangle, TrendingUp, Lightbulb, CheckCircle2 } from 'lucide-react';
import { cn } from '@/lib/utils';

export function StudentDashboard() {
  const { data, recommend, isRecommending, getDemoRecommendations } = useAnalytics();
  const [selectedStudent, setSelectedStudent] = useState<string>('');

  const students = useMemo(() => {
    if (!data) return [];
    return Array.from(new Set(data.predictions.map(p => p.student_id))).sort((a,b) => a - b);
  }, [data]);

  const studentData = useMemo(() => {
    if (!data || !selectedStudent) return [];
    return data.predictions.filter(p => p.student_id.toString() === selectedStudent);
  }, [data, selectedStudent]);

  const overallRisk = useMemo(() => {
    if (studentData.length === 0) return null;
    const hasHigh = studentData.some(d => d.risk_level === 'HIGH');
    const hasMed = studentData.some(d => d.risk_level === 'MEDIUM');
    return hasHigh ? 'HIGH' : hasMed ? 'MEDIUM' : 'LOW';
  }, [studentData]);

  const handleFetchRecommendations = async () => {
    if (!data || !selectedStudent) return;
    if (data.isDemo) {
      // Demo mode handles recs locally via a toast or simulated state
      return;
    }
    const payload = {
      students: studentData.map(d => ({
        student_id: d.student_id,
        course: d.course,
        risk_level: d.risk_level
      }))
    };
    await recommend(payload);
  };

  if (!data) return null;

  return (
    <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
        <div>
          <h2 className="text-2xl font-display font-bold text-slate-900">Student Profile</h2>
          <p className="text-slate-500 text-sm mt-1">Individual performance tracking and interventions</p>
        </div>
        <div className="w-full sm:w-64">
          <Select value={selectedStudent} onValueChange={setSelectedStudent}>
            <SelectTrigger className="rounded-xl border-slate-200">
              <SelectValue placeholder="Select Student ID" />
            </SelectTrigger>
            <SelectContent className="max-h-[300px]">
              {students.map(id => (
                <SelectItem key={id} value={id.toString()}>Student #{id}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {studentData.length > 0 && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card className="md:col-span-2 border-slate-200 shadow-sm rounded-2xl overflow-hidden">
              <CardHeader className="bg-slate-50/50 border-b border-slate-100">
                <CardTitle className="text-lg font-semibold">Course Performance</CardTitle>
              </CardHeader>
              <CardContent className="p-6 h-[300px]">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={studentData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                    <XAxis dataKey="course" axisLine={false} tickLine={false} tick={{fill: '#64748b'}} />
                    <YAxis domain={[0, 100]} axisLine={false} tickLine={false} tick={{fill: '#64748b'}} />
                    <Tooltip cursor={{fill: '#f1f5f9'}} contentStyle={{borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)'}} />
                    <Bar dataKey="score" name="Score" radius={[4, 4, 0, 0]}>
                      {studentData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.score < 50 ? '#ef4444' : '#3b82f6'} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card className="border-slate-200 shadow-sm rounded-2xl">
              <CardHeader className="bg-slate-50/50 border-b border-slate-100">
                <CardTitle className="text-lg font-semibold">Risk Assessment</CardTitle>
              </CardHeader>
              <CardContent className="p-6 flex flex-col items-center justify-center h-full min-h-[300px]">
                <div className={cn(
                  "w-32 h-32 rounded-full flex items-center justify-center mb-6 shadow-inner",
                  overallRisk === 'HIGH' ? 'bg-red-50 text-red-600 border-8 border-red-100' : 
                  overallRisk === 'MEDIUM' ? 'bg-amber-50 text-amber-600 border-8 border-amber-100' : 
                  'bg-emerald-50 text-emerald-600 border-8 border-emerald-100'
                )}>
                  {overallRisk === 'HIGH' ? <AlertTriangle className="w-12 h-12" /> : 
                   overallRisk === 'MEDIUM' ? <TrendingUp className="w-12 h-12" /> : 
                   <CheckCircle2 className="w-12 h-12" />}
                </div>
                <h3 className="text-2xl font-bold mb-2">{overallRisk} RISK</h3>
                <p className="text-center text-slate-500 text-sm">
                  Based on combined academic and attendance indicators across {studentData.length} active courses.
                </p>
              </CardContent>
            </Card>
          </div>

          <Card className="border-slate-200 shadow-sm rounded-2xl bg-gradient-to-br from-white to-slate-50">
            <CardHeader className="border-b border-slate-100 flex flex-row items-center justify-between py-4">
              <CardTitle className="text-lg font-semibold flex items-center gap-2">
                <Lightbulb className="w-5 h-5 text-amber-500" />
                Intervention Recommendations
              </CardTitle>
              {!data.isDemo && (
                <Button variant="outline" size="sm" onClick={handleFetchRecommendations} disabled={isRecommending} className="rounded-lg">
                  {isRecommending ? "Loading..." : "Request AI Analysis"}
                </Button>
              )}
            </CardHeader>
            <CardContent className="p-6">
              {data.isDemo ? (
                <ul className="space-y-3">
                  {getDemoRecommendations(parseInt(selectedStudent), overallRisk || 'LOW').map((rec, i) => (
                    <li key={i} className="flex items-start gap-3 bg-white p-4 rounded-xl border border-slate-100 shadow-sm">
                      <div className="w-6 h-6 rounded-full bg-primary/10 text-primary flex items-center justify-center shrink-0 mt-0.5 text-sm font-semibold">
                        {i+1}
                      </div>
                      <span className="text-slate-700 leading-relaxed">{rec}</span>
                    </li>
                  ))}
                </ul>
              ) : data.recommendations[parseInt(selectedStudent)] ? (
                <ul className="space-y-3">
                  {data.recommendations[parseInt(selectedStudent)].map((rec, i) => (
                    <li key={i} className="flex items-start gap-3 bg-white p-4 rounded-xl border border-slate-100 shadow-sm">
                       <div className="w-6 h-6 rounded-full bg-primary/10 text-primary flex items-center justify-center shrink-0 mt-0.5 text-sm font-semibold">
                        {i+1}
                      </div>
                      <span className="text-slate-700 leading-relaxed">{rec}</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="text-center py-8 text-slate-500">
                  Click 'Request AI Analysis' to generate personalized interventions based on current metrics.
                </div>
              )}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
