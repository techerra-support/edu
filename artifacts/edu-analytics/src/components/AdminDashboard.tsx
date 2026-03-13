import { useMemo } from 'react';
import { useAnalytics } from '@/hooks/use-analytics';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { Badge } from '@/components/ui/badge';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

export function AdminDashboard() {
  const { data } = useAnalytics();

  const metrics = useMemo(() => {
    if (!data || data.predictions.length === 0) return null;
    const total = data.predictions.length;
    const high = data.predictions.filter(d => d.risk_level === 'HIGH').length;
    const med = data.predictions.filter(d => d.risk_level === 'MEDIUM').length;
    const low = data.predictions.filter(d => d.risk_level === 'LOW').length;
    
    // Aggregate by course
    const courseStatsMap: Record<string, { totalScore: number, count: number }> = {};
    data.predictions.forEach(p => {
      if (!courseStatsMap[p.course]) courseStatsMap[p.course] = { totalScore: 0, count: 0 };
      courseStatsMap[p.course].totalScore += p.score;
      courseStatsMap[p.course].count += 1;
    });

    const courseAverages = Object.entries(courseStatsMap).map(([course, stats]) => ({
      course,
      avgScore: Number((stats.totalScore / stats.count).toFixed(1))
    })).sort((a,b) => b.avgScore - a.avgScore);

    return { total, high, med, low, courseAverages };
  }, [data]);

  if (!data || !metrics) return null;

  const pieData = [
    { name: 'Low Risk', value: metrics.low, color: '#10b981' },
    { name: 'Medium Risk', value: metrics.med, color: '#f59e0b' },
    { name: 'High Risk', value: metrics.high, color: '#ef4444' },
  ];

  return (
    <div className="space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
        <h2 className="text-2xl font-display font-bold text-slate-900">Institutional Overview</h2>
        <p className="text-slate-500 text-sm mt-1">Cross-departmental analytics and structural health</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="border-slate-200 shadow-sm rounded-2xl overflow-hidden">
          <CardHeader className="bg-slate-50/50 border-b border-slate-100">
            <CardTitle className="text-lg font-semibold">Institution Risk Distribution</CardTitle>
          </CardHeader>
          <CardContent className="p-6 h-[300px] flex items-center justify-center">
             <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={pieData}
                  cx="50%"
                  cy="50%"
                  innerRadius={70}
                  outerRadius={100}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {pieData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip 
                  formatter={(value: number) => [`${value} Students`, 'Count']}
                  contentStyle={{borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)'}} 
                />
              </PieChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card className="border-slate-200 shadow-sm rounded-2xl overflow-hidden">
          <CardHeader className="bg-slate-50/50 border-b border-slate-100">
            <CardTitle className="text-lg font-semibold">Average Score by Course</CardTitle>
          </CardHeader>
          <CardContent className="p-6 h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={metrics.courseAverages} layout="vertical" margin={{ top: 5, right: 30, left: 20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
                <XAxis type="number" domain={[0, 100]} axisLine={false} tickLine={false} tick={{fill: '#64748b'}} />
                <YAxis dataKey="course" type="category" axisLine={false} tickLine={false} tick={{fill: '#334155', fontWeight: 500}} />
                <Tooltip cursor={{fill: '#f1f5f9'}} contentStyle={{borderRadius: '8px', border: 'none'}} />
                <Bar dataKey="avgScore" name="Avg Score" fill="#3b82f6" radius={[0, 4, 4, 0]} barSize={24} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <Card className="border-slate-200 shadow-sm rounded-2xl overflow-hidden">
        <CardHeader className="bg-slate-50/50 border-b border-slate-100">
          <CardTitle className="text-lg font-semibold">Global Student Registry</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
           <div className="max-h-[500px] overflow-auto">
            <Table>
              <TableHeader className="bg-slate-50 sticky top-0 z-10 shadow-sm">
                <TableRow>
                  <TableHead className="font-semibold text-slate-700">ID</TableHead>
                  <TableHead className="font-semibold text-slate-700">Course</TableHead>
                  <TableHead className="font-semibold text-slate-700 text-right">Score</TableHead>
                  <TableHead className="font-semibold text-slate-700 text-right">Attendance</TableHead>
                  <TableHead className="font-semibold text-slate-700 text-center">Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.predictions.slice(0, 100).map((s, idx) => (
                  <TableRow key={`${s.student_id}-${s.course}-${idx}`} className="hover:bg-slate-50/80">
                    <TableCell className="font-medium text-slate-600">#{s.student_id}</TableCell>
                    <TableCell className="font-semibold">{s.course}</TableCell>
                    <TableCell className="text-right">{s.score.toFixed(1)}</TableCell>
                    <TableCell className="text-right">{s.attendance.toFixed(1)}%</TableCell>
                    <TableCell className="text-center">
                       <Badge variant="outline" className={cn(
                         "border-none px-3 py-1 rounded-full",
                         s.risk_level === 'HIGH' ? "bg-red-100 text-red-700" :
                         s.risk_level === 'MEDIUM' ? "bg-amber-100 text-amber-700" :
                         "bg-emerald-100 text-emerald-700"
                       )}>
                         {s.risk_level} RISK
                       </Badge>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            {data.predictions.length > 100 && (
              <div className="p-4 text-center text-sm text-slate-500 bg-slate-50 border-t border-slate-100">
                Showing first 100 records. Export data for full analysis.
              </div>
            )}
           </div>
        </CardContent>
      </Card>
    </div>
  );
}
