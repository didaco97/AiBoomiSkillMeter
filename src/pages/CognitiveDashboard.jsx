import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { AlertTriangle, Brain, Clock3, Loader2, Orbit } from 'lucide-react';

import { DashboardLayout } from '@/components/layout/DashboardLayout';
import { Button } from '@/components/ui/button';
import { CognitiveStatCard } from '@/components/cognitive/CognitiveStatCard';
import { CognitiveRadar } from '@/components/cognitive/CognitiveRadar';
import { VelocityGraph } from '@/components/cognitive/VelocityGraph';
import { RetentionDecay } from '@/components/cognitive/RetentionDecay';
import { LagReport } from '@/components/cognitive/LagReport';
import { ConceptHeatmap } from '@/components/cognitive/ConceptHeatmap';
import { RecallSchedule } from '@/components/cognitive/RecallSchedule';
import { WeeklyBrief } from '@/components/cognitive/WeeklyBrief';
import { useAuth } from '@/contexts/AuthContext';
import { useLearning } from '@/contexts/LearningContext';
import { useToast } from '@/hooks/use-toast';

const API_URL = 'http://127.0.0.1:8001/api';

export default function CognitiveDashboard() {
  const { authFetch } = useAuth();
  const { updateProgress } = useLearning();
  const navigate = useNavigate();
  const { toast } = useToast();

  const [dashboard, setDashboard] = useState(null);
  const [weeklyBrief, setWeeklyBrief] = useState(null);
  const [weeklyBriefLoading, setWeeklyBriefLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [completingRecallId, setCompletingRecallId] = useState(null);

  const loadWeeklyBrief = useCallback(async () => {
    try {
      setWeeklyBriefLoading(true);
      const response = await authFetch(`${API_URL}/cognitive/weekly-brief/`);
      if (!response.ok) {
        throw new Error('Failed to load weekly brief');
      }

      const data = await response.json();
      setWeeklyBrief(data);
    } catch (error) {
      console.error('Load weekly brief error:', error);
      setWeeklyBrief(null);
    } finally {
      setWeeklyBriefLoading(false);
    }
  }, [authFetch]);

  const loadDashboard = useCallback(async () => {
    try {
      setLoading(true);
      const response = await authFetch(`${API_URL}/cognitive/dashboard/`);
      if (!response.ok) {
        throw new Error('Failed to load cognitive dashboard');
      }

      const data = await response.json();
      setDashboard(data);
    } catch (error) {
      console.error('Load cognitive dashboard error:', error);
      toast({
        title: 'Dashboard Error',
        description: error.message,
        variant: 'destructive',
      });
    } finally {
      setLoading(false);
    }
  }, [authFetch, toast]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    if (dashboard?.summary?.scoredConcepts) {
      void loadWeeklyBrief();
      return;
    }

    setWeeklyBrief(null);
    setWeeklyBriefLoading(false);
  }, [dashboard?.summary?.scoredConcepts, loadWeeklyBrief]);

  const handleCompleteRecall = useCallback(async (sessionId, score) => {
    try {
      setCompletingRecallId(sessionId);
      const response = await authFetch(`${API_URL}/cognitive/recall/${sessionId}/complete/`, {
        method: 'POST',
        body: JSON.stringify({ score }),
      });
      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(data.error || 'Failed to complete recall session');
      }

      await loadDashboard();
      updateProgress();
      toast({
        title: 'Recall saved',
        description: data.nextSession
          ? `Next review scheduled for ${new Date(data.nextSession.scheduled_date).toLocaleDateString()}.`
          : 'Your recall result has been logged.',
      });
    } catch (error) {
      console.error('Complete recall error:', error);
      toast({
        title: 'Recall Error',
        description: error.message,
        variant: 'destructive',
      });
    } finally {
      setCompletingRecallId(null);
    }
  }, [authFetch, loadDashboard, toast, updateProgress]);

  if (loading) {
    return (
      <DashboardLayout>
        <div className="flex min-h-[60vh] items-center justify-center">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      </DashboardLayout>
    );
  }

  const summary = dashboard?.summary || {
    scoredConcepts: 0,
    laggedConcepts: 0,
    pendingRecallCount: 0,
    highRiskConcepts: 0,
  };
  const profile = dashboard?.profile || {};

  if (!summary.scoredConcepts) {
    return (
      <DashboardLayout>
        <div className="mx-auto max-w-4xl space-y-6">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
            <h1 className="font-heading text-3xl font-bold">Brain Map</h1>
            <p className="mt-2 text-muted-foreground">
              Submit a few lesson quizzes to build your learning profile, retention map, and recall queue.
            </p>
          </motion.div>

          <div className="rounded-none border-2 border-black bg-white p-10 shadow-[8px_8px_0px_0px_#000]">
            <div className="mx-auto max-w-2xl text-center">
              <Brain className="mx-auto h-14 w-14" />
              <h2 className="mt-6 font-heading text-2xl font-bold">Your cognitive dashboard is warming up</h2>
              <p className="mt-3 text-muted-foreground">
                Watch a lesson and submit its quiz. Add an explanation in your own words for richer reasoning signals. That gives us enough signal to score comprehension, schedule recall, and render the full dashboard.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-3">
                <Button
                  onClick={() => navigate('/learn')}
                  className="rounded-none border-2 border-black bg-black text-white shadow-[4px_4px_0px_0px_#000] transition-all hover:translate-x-[4px] hover:translate-y-[4px] hover:bg-black/90 hover:shadow-none"
                >
                  Continue Learning
                </Button>
                <Button
                  variant="outline"
                  onClick={() => navigate('/roadmap')}
                  className="rounded-none border-2 border-black bg-white shadow-[4px_4px_0px_0px_#000] transition-all hover:translate-x-[4px] hover:translate-y-[4px] hover:shadow-none"
                >
                  View Roadmap
                </Button>
              </div>
            </div>
          </div>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="font-heading text-3xl font-bold">Brain Map</h1>
            <p className="mt-2 max-w-2xl text-muted-foreground">
              A concept-level view of your learning profile, retention risk, lag zones, and recall momentum.
            </p>
          </div>
          <Button
            variant="outline"
            onClick={() => navigate('/learn')}
            className="rounded-none border-2 border-black bg-white shadow-[4px_4px_0px_0px_#000] transition-all hover:translate-x-[4px] hover:translate-y-[4px] hover:shadow-none"
          >
            Return to Learn
          </Button>
        </motion.div>

        <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
          <CognitiveStatCard
            icon={Brain}
            label="Scored Concepts"
            value={summary.scoredConcepts}
            detail={`${profile.overallCognitiveIndex || 0} overall index`}
            accentClass="text-primary"
          />
          <CognitiveStatCard
            icon={Orbit}
            label="Lag Zones"
            value={summary.laggedConcepts}
            detail={profile.dominant_lag_type ? `Primary lag: ${profile.dominant_lag_type.replace(/_/g, ' ')}` : 'No dominant lag yet'}
            accentClass="text-orange-600"
          />
          <CognitiveStatCard
            icon={Clock3}
            label="Pending Recall"
            value={summary.pendingRecallCount}
            detail={profile.best_focus_window ? `Best focus: ${profile.best_focus_window}` : 'Best focus window still calibrating'}
            accentClass="text-emerald-700"
          />
          <CognitiveStatCard
            icon={AlertTriangle}
            label="High Risk Concepts"
            value={summary.highRiskConcepts}
            detail="Retention risk needs early attention"
            accentClass="text-red-600"
          />
        </div>

        <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
          <CognitiveRadar data={dashboard.radar} />
          <WeeklyBrief
            brief={weeklyBrief}
            loading={weeklyBriefLoading}
            profile={dashboard.profile}
            summary={dashboard.summary}
          />
        </div>

        <div className="grid gap-6 xl:grid-cols-2">
          <VelocityGraph data={dashboard.velocity} />
          <RetentionDecay data={dashboard.retentionDecay} />
        </div>

        <ConceptHeatmap items={dashboard.heatmap} />

        <div className="grid gap-6 xl:grid-cols-[1.1fr_0.9fr]">
          <LagReport items={dashboard.lagZones} />
          <RecallSchedule
            sessions={dashboard.recallSchedule}
            completingRecallId={completingRecallId}
            onComplete={handleCompleteRecall}
          />
        </div>
      </div>
    </DashboardLayout>
  );
}
