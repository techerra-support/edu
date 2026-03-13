import { useState, useMemo } from 'react';
import { useMutation } from '@tanstack/react-query';
import { 
  predictRisk, 
  getRecommendations,
  PredictRequest,
  RecommendRequest,
  StudentPrediction,
  StudentRecommendation
} from '@workspace/api-client-react';
import { getAuthHeaders } from './use-auth';

// Define the shape of our internal application state for the dashboard
export type AppDataState = {
  predictions: StudentPrediction[];
  recommendations: Record<number, string[]>;
  isDemo: boolean;
};

export function useAnalytics() {
  const [dataState, setDataState] = useState<AppDataState | null>(null);

  const predictMutation = useMutation({
    mutationFn: async (data: PredictRequest) => {
      return await predictRisk(data, { headers: getAuthHeaders() });
    },
    onSuccess: (data) => {
      setDataState({
        predictions: data,
        recommendations: {},
        isDemo: false
      });
    }
  });

  const recommendMutation = useMutation({
    mutationFn: async (data: RecommendRequest) => {
      return await getRecommendations(data, { headers: getAuthHeaders() });
    },
    onSuccess: (data) => {
      setDataState(prev => {
        if (!prev) return prev;
        const newRecs = { ...prev.recommendations };
        data.forEach(r => {
          newRecs[r.student_id] = r.recommendations;
        });
        return { ...prev, recommendations: newRecs };
      });
    }
  });

  const generateDemoData = () => {
    const n_students = 200;
    const courses = ["MTH101", "CSC201", "PHY102", "ENG103", "STA210"];
    const predictions: StudentPrediction[] = [];

    for (let i = 1; i <= n_students; i++) {
      const course = courses[Math.floor(Math.random() * courses.length)];
      // Generate somewhat realistic distributions
      const scoreBase = 65 + (Math.random() * 24 - 12);
      const score = Math.max(0, Math.min(100, scoreBase));
      
      const attBase = 80 + (Math.random() * 20 - 10);
      const attendance = Math.max(0, Math.min(100, attBase));

      const perf = 0.7 * score + 0.3 * attendance;
      const risk_prob = 1 - (perf / 100);
      
      let risk_level: "LOW" | "MEDIUM" | "HIGH" = "LOW";
      if (risk_prob >= 0.7) risk_level = "HIGH";
      else if (risk_prob >= 0.4) risk_level = "MEDIUM";

      predictions.push({
        student_id: i,
        course,
        score: Number(score.toFixed(1)),
        attendance: Number(attendance.toFixed(1)),
        risk_probability: Number(risk_prob.toFixed(3)),
        risk_level,
      });
    }

    setDataState({
      predictions,
      recommendations: {}, // Demo mode will generate these client side or rely on generic logic
      isDemo: true
    });
  };

  const getDemoRecommendations = (studentId: number, riskLevel: string) => {
    if (riskLevel === 'HIGH') {
      return [
        'Schedule advisor meeting this week',
        'Attend all upcoming classes',
        'Join study group',
        'Book tutoring session'
      ];
    }
    if (riskLevel === 'MEDIUM') {
      return [
        'Review last 3 weeks material',
        'Increase weekly study hours',
        'Ask questions in lectures'
      ];
    }
    return [
      'Explore advanced materials',
      'Mentor a peer',
      'Plan next semester courses'
    ];
  };

  const clearData = () => setDataState(null);

  return {
    data: dataState,
    predict: predictMutation.mutateAsync,
    isPredicting: predictMutation.isPending,
    recommend: recommendMutation.mutateAsync,
    isRecommending: recommendMutation.isPending,
    generateDemoData,
    getDemoRecommendations,
    clearData
  };
}
