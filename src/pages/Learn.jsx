import { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { DashboardLayout } from '@/components/layout/DashboardLayout';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { useLearning } from '@/contexts/LearningContext';
import { useAuth } from '@/contexts/AuthContext';
import {
  ArrowLeft,
  Brain,
  CheckCircle2,
  CheckSquare,
  ExternalLink,
  FileText,
  Loader2,
  PlayCircle,
} from 'lucide-react';
import { motion } from 'framer-motion';
import { RadioGroup, RadioGroupItem } from '@/components/ui/radio-group';
import { Label } from '@/components/ui/label';
import { useToast } from '@/hooks/use-toast';
import ReactMarkdown from 'react-markdown';
import { CognitiveSignalCollector } from '@/lib/cognitiveSignals';
import { buildYouTubeWatchUrl, extractYouTubeVideoId, loadYouTubeIframeAPI } from '@/lib/youtube';

const API_URL = 'http://127.0.0.1:8001/api';
const NOTES_PLACEHOLDER_TEXT = 'Notes will be generated';

function getQuestionKey(question, index) {
  return question.id ?? index;
}

function hasGeneratedNotes(concept) {
  return Boolean(
    concept?.notes && !concept.notes.includes(NOTES_PLACEHOLDER_TEXT)
  );
}

function formatReasoningLevel(level) {
  if (level === 'transferable') {
    return 'Transferable';
  }
  if (level === 'conceptual') {
    return 'Conceptual';
  }
  return 'Surface';
}

function getReasoningBadgeVariant(level) {
  if (level === 'transferable') {
    return 'default';
  }
  if (level === 'conceptual') {
    return 'secondary';
  }
  return 'outline';
}

export default function Learn() {
  const {
    currentRoadmap,
    markConceptComplete,
    selectConcept,
    submitAssessment,
  } = useLearning();
  const { authFetch, user } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();

  const currentChapter = currentRoadmap?.course?.chapters?.[currentRoadmap.currentChapter];
  const currentConcept = currentChapter?.concepts?.[currentRoadmap.currentConcept];

  const [currentTab, setCurrentTab] = useState('video');
  const [assessmentAnswers, setAssessmentAnswers] = useState({});
  const [showResults, setShowResults] = useState(false);
  const [notes, setNotes] = useState(null);
  const [notesLoading, setNotesLoading] = useState(false);
  const [quiz, setQuiz] = useState(null);
  const [quizLoading, setQuizLoading] = useState(false);
  const [assessmentId, setAssessmentId] = useState(null);
  const [assessmentSubmitted, setAssessmentSubmitted] = useState(false);
  const [submittingAssessment, setSubmittingAssessment] = useState(false);
  const [explanationText, setExplanationText] = useState('');
  const [explanationResult, setExplanationResult] = useState(null);
  const [evaluatingExplanation, setEvaluatingExplanation] = useState(false);
  const [playerReady, setPlayerReady] = useState(false);
  const [playerError, setPlayerError] = useState(false);

  const collectorRef = useRef(null);
  const playerMountRef = useRef(null);
  const playerRef = useRef(null);
  const playbackMonitorRef = useRef(null);
  const playerReadyRef = useRef(false);
  const lastPlaybackTimeRef = useRef(0);
  const lastKnownVideoTimeRef = useRef(0);
  const lastProgressBucketRef = useRef(-1);
  const maxWatchPercentageRef = useRef(0);
  const notesContainerRef = useRef(null);
  const notesOpenedAtRef = useRef(null);
  const notesVisitCountRef = useRef(0);
  const lastNotesScrollSampleRef = useRef({ top: 0, time: 0 });
  const quizLoadedAtRef = useRef(0);
  const questionFirstAnswerTimeRef = useRef({});

  const closeNotesSession = useCallback(() => {
    if (!notesOpenedAtRef.current || !collectorRef.current) {
      return;
    }

    collectorRef.current.log('NOTES_DWELL', {
      section_id: 'notes_overview',
      dwell_ms: Date.now() - notesOpenedAtRef.current,
    });
    notesOpenedAtRef.current = null;
  }, []);

  const destroyPlayer = useCallback((logAbandon = true) => {
    if (playbackMonitorRef.current) {
      window.clearInterval(playbackMonitorRef.current);
      playbackMonitorRef.current = null;
    }

    const player = playerRef.current;
    if (player) {
      if (playerReadyRef.current) {
        const currentTime = player.getCurrentTime?.() || 0;
        const duration = player.getDuration?.() || 0;
        lastKnownVideoTimeRef.current = currentTime;

        if (logAbandon && collectorRef.current) {
          const watchPercentage = duration > 0
            ? Math.max(
              maxWatchPercentageRef.current,
              Math.round((currentTime / duration) * 100)
            )
            : maxWatchPercentageRef.current;

          if (watchPercentage > 0 && watchPercentage < 95) {
            collectorRef.current.log('VIDEO_ABANDON', {
              watch_percentage: watchPercentage,
              current_time_seconds: Math.round(currentTime),
            });
          }
        }
      }

      playerReadyRef.current = false;
      playerRef.current = null;
      player.destroy?.();
    }

    setPlayerReady(false);
  }, []);

  const resetConceptSessionState = useCallback(() => {
    setCurrentTab('video');
    setAssessmentAnswers({});
    setShowResults(false);
    setNotes(null);
    setNotesLoading(false);
    setQuiz(null);
    setQuizLoading(false);
    setAssessmentId(null);
    setAssessmentSubmitted(false);
    setSubmittingAssessment(false);
    setExplanationText('');
    setExplanationResult(null);
    setEvaluatingExplanation(false);
    setPlayerReady(false);
    setPlayerError(false);
    playerReadyRef.current = false;

    lastPlaybackTimeRef.current = 0;
    lastKnownVideoTimeRef.current = 0;
    lastProgressBucketRef.current = -1;
    maxWatchPercentageRef.current = 0;
    notesOpenedAtRef.current = null;
    notesVisitCountRef.current = 0;
    lastNotesScrollSampleRef.current = { top: 0, time: 0 };
    quizLoadedAtRef.current = 0;
    questionFirstAnswerTimeRef.current = {};
  }, []);

  useEffect(() => {
    if (!currentConcept) {
      return undefined;
    }

    closeNotesSession();
    destroyPlayer(false);
    resetConceptSessionState();

    collectorRef.current?.destroy();
    collectorRef.current = new CognitiveSignalCollector({
      conceptId: currentConcept.id,
      userId: user?.id ?? 'anonymous',
    });

    return () => {
      closeNotesSession();
      destroyPlayer(true);
      const collector = collectorRef.current;
      collectorRef.current = null;
      void collector?.destroy();
    };
  }, [currentConcept?.id, user?.id, closeNotesSession, destroyPlayer, resetConceptSessionState]);

  useEffect(() => {
    if (!currentConcept || currentTab !== 'video') {
      destroyPlayer(true);
      return undefined;
    }

    const videoId = extractYouTubeVideoId(currentConcept.videoUrl);
    if (!videoId || !playerMountRef.current) {
      return undefined;
    }

    let cancelled = false;

    const startPlaybackMonitor = () => {
      if (playbackMonitorRef.current || !playerRef.current) {
        return;
      }

      playbackMonitorRef.current = window.setInterval(() => {
        const player = playerRef.current;
        if (!player) {
          return;
        }

        const currentTime = player.getCurrentTime?.() || 0;
        const duration = player.getDuration?.() || 0;

        if (currentTime + 2 < lastPlaybackTimeRef.current && collectorRef.current) {
          collectorRef.current.log('VIDEO_REPLAY', {
            from_seconds: Math.round(lastPlaybackTimeRef.current),
            to_seconds: Math.round(currentTime),
            replay_span_seconds: Math.round(lastPlaybackTimeRef.current - currentTime),
          });
        }

        lastPlaybackTimeRef.current = currentTime;
        lastKnownVideoTimeRef.current = currentTime;

        if (duration > 0) {
          const watchPercentage = Math.min(
            100,
            Math.round((currentTime / duration) * 100)
          );
          maxWatchPercentageRef.current = Math.max(
            maxWatchPercentageRef.current,
            watchPercentage
          );

          const bucket = Math.floor(watchPercentage / 20);
          if (bucket > lastProgressBucketRef.current && collectorRef.current) {
            lastProgressBucketRef.current = bucket;
            collectorRef.current.log('VIDEO_PROGRESS', {
              watch_percentage: watchPercentage,
              current_time_seconds: Math.round(currentTime),
            });
          }
        }
      }, 1000);
    };

    const stopPlaybackMonitor = () => {
      if (playbackMonitorRef.current) {
        window.clearInterval(playbackMonitorRef.current);
        playbackMonitorRef.current = null;
      }
    };

    loadYouTubeIframeAPI()
      .then((YT) => {
        if (cancelled || !playerMountRef.current) {
          return;
        }

        playerReadyRef.current = false;
        playerRef.current = new YT.Player(playerMountRef.current, {
          videoId,
          playerVars: {
            enablejsapi: 1,
            origin: window.location.origin,
            playsinline: 1,
            rel: 0,
            modestbranding: 1,
            start: Math.max(0, Math.floor(lastKnownVideoTimeRef.current)),
          },
          events: {
            onReady: () => {
              if (cancelled) {
                return;
              }
              playerReadyRef.current = true;
              setPlayerReady(true);
              setPlayerError(false);
              lastPlaybackTimeRef.current = lastKnownVideoTimeRef.current;
            },
            onStateChange: (event) => {
              if (!collectorRef.current || !playerRef.current) {
                return;
              }

              if (event.data === YT.PlayerState.PLAYING) {
                startPlaybackMonitor();
              } else {
                stopPlaybackMonitor();
              }

              if (event.data === YT.PlayerState.PAUSED) {
                collectorRef.current.log('VIDEO_PAUSE', {
                  timestamp_seconds: Math.round(playerRef.current.getCurrentTime?.() || 0),
                  duration_ms: 0,
                });
              }

              if (event.data === YT.PlayerState.ENDED) {
                lastKnownVideoTimeRef.current = playerRef.current.getDuration?.() || 0;
                maxWatchPercentageRef.current = 100;
                lastProgressBucketRef.current = 5;
                collectorRef.current.log('VIDEO_PROGRESS', {
                  watch_percentage: 100,
                  current_time_seconds: Math.round(lastKnownVideoTimeRef.current),
                });
              }
            },
            onPlaybackRateChange: (event) => {
              collectorRef.current?.log('VIDEO_SPEED_CHANGE', {
                speed: event.data,
                timestamp_seconds: Math.round(playerRef.current?.getCurrentTime?.() || 0),
              });
            },
          },
        });
      })
      .catch((error) => {
        console.error('YouTube player initialization failed:', error);
        playerReadyRef.current = false;
        setPlayerError(true);
      });

    return () => {
      cancelled = true;
      stopPlaybackMonitor();
      destroyPlayer(true);
    };
  }, [currentConcept?.id, currentConcept?.videoUrl, currentTab, destroyPlayer]);

  const handleGenerateNotes = useCallback(async (conceptId) => {
    if (notesLoading || notes) {
      return;
    }

    setNotesLoading(true);
    try {
      const response = await authFetch(`${API_URL}/concepts/${conceptId}/generate-notes/`, {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error('Failed to generate notes');
      }

      const data = await response.json();
      setNotes(data.notes);
      if (!data.cached) {
        toast({
          title: 'Notes Generated!',
          description: 'AI-powered notes are ready.',
        });
      }
    } catch (error) {
      console.error('Notes generation error:', error);
      toast({
        title: 'Error',
        description: error.message,
        variant: 'destructive',
      });
    } finally {
      setNotesLoading(false);
    }
  }, [authFetch, notes, notesLoading, toast]);

  const handleGenerateQuiz = useCallback(async (conceptId) => {
    if (quizLoading || quiz) {
      return;
    }

    setQuizLoading(true);
    try {
      const response = await authFetch(`${API_URL}/concepts/${conceptId}/generate-quiz/`, {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error('Failed to generate quiz');
      }

      const data = await response.json();
      setQuiz(data.quiz || []);
      setAssessmentId(data.assessment_id || null);
      quizLoadedAtRef.current = Date.now();

      if (!data.cached) {
        toast({
          title: 'Quiz Generated!',
          description: 'Test your knowledge.',
        });
      }
    } catch (error) {
      console.error('Quiz generation error:', error);
      toast({
        title: 'Error',
        description: error.message,
        variant: 'destructive',
      });
    } finally {
      setQuizLoading(false);
    }
  }, [authFetch, quiz, quizLoading, toast]);

  const handleTabChange = useCallback((nextTab) => {
    if (currentTab === 'notes' && nextTab !== 'notes') {
      closeNotesSession();
    }

    setCurrentTab(nextTab);

    if (nextTab === 'notes' && currentConcept) {
      notesVisitCountRef.current += 1;
      notesOpenedAtRef.current = Date.now();

      if (notesVisitCountRef.current > 1) {
        collectorRef.current?.log('NOTES_REVISIT', {
          section_id: 'notes_overview',
          revisit_count: notesVisitCountRef.current,
        });
      }

      if (!notes && !hasGeneratedNotes(currentConcept)) {
        void handleGenerateNotes(currentConcept.id);
      }
    }

    if (nextTab === 'assessment' && currentConcept && !quiz) {
      void handleGenerateQuiz(currentConcept.id);
    }
  }, [closeNotesSession, currentConcept, currentTab, handleGenerateNotes, handleGenerateQuiz, notes, quiz]);

  const handleNotesScroll = useCallback((event) => {
    if (currentTab !== 'notes' || !collectorRef.current) {
      return;
    }

    const now = Date.now();
    const top = event.currentTarget.scrollTop;
    const lastSample = lastNotesScrollSampleRef.current;
    const elapsedMs = now - lastSample.time;

    if (elapsedMs < 1000) {
      return;
    }

    const velocity = elapsedMs > 0
      ? Math.round(Math.abs(top - lastSample.top) / (elapsedMs / 1000))
      : 0;

    collectorRef.current.log('NOTES_SCROLL', {
      section_id: 'notes_overview',
      scroll_top: Math.round(top),
      velocity_px_per_sec: velocity,
    });

    lastNotesScrollSampleRef.current = { top, time: now };
  }, [currentTab]);

  const handleAnswerSelect = useCallback((question, index, answer) => {
    const questionKey = getQuestionKey(question, index);
    const previousAnswer = assessmentAnswers[questionKey];
    const firstInteractionAt = questionFirstAnswerTimeRef.current[questionKey] ?? quizLoadedAtRef.current ?? Date.now();
    questionFirstAnswerTimeRef.current[questionKey] = firstInteractionAt;
    const timeTaken = Date.now() - firstInteractionAt;

    if (previousAnswer && collectorRef.current) {
      collectorRef.current.log('QUIZ_CHANGE', {
        question_id: questionKey,
        from_answer: previousAnswer,
        to_answer: answer,
        time_ms: timeTaken,
      });
    }

    collectorRef.current?.log('QUIZ_ANSWER', {
      question_id: questionKey,
      answer,
      time_ms: timeTaken,
      is_correct: answer === question.correctAnswer,
    });

    setAssessmentAnswers((prev) => ({
      ...prev,
      [questionKey]: answer,
    }));
  }, [assessmentAnswers]);

  const handleSubmitAssessment = useCallback(async ({ silent = false } = {}) => {
    if (!assessmentId || !quiz?.length || assessmentSubmitted) {
      return null;
    }

    setSubmittingAssessment(true);

    try {
      let correct = 0;
      const answersPayload = quiz.map((question, index) => {
        const questionKey = getQuestionKey(question, index);
        const selectedAnswer = assessmentAnswers[questionKey] ?? null;
        const isCorrect = selectedAnswer === question.correctAnswer;

        if (isCorrect) {
          correct += 1;
        }

        return {
          questionId: questionKey,
          question: question.question,
          selectedAnswer,
          correctAnswer: question.correctAnswer,
          isCorrect,
        };
      });

      const score = Math.round((correct / quiz.length) * 100);
      const result = await submitAssessment(assessmentId, score, answersPayload);

      collectorRef.current?.log('QUIZ_SUBMIT', {
        assessment_id: assessmentId,
        score,
        total_questions: quiz.length,
        correct_count: correct,
      });

      setAssessmentSubmitted(true);
      setShowResults(true);

      if (!silent) {
        toast({
          title: `Score: ${correct}/${quiz.length}`,
          description: correct === quiz.length ? 'Perfect score!' : 'Results saved to your progress.',
        });
      }

      return result;
    } catch (error) {
      console.error('Submit assessment error:', error);
      toast({
        title: 'Assessment Error',
        description: error.message,
        variant: 'destructive',
      });
      return null;
    } finally {
      setSubmittingAssessment(false);
    }
  }, [assessmentAnswers, assessmentId, assessmentSubmitted, quiz, submitAssessment, toast]);

  const handleOpenStudyRoom = useCallback(() => {
    if (!currentConcept) {
      return;
    }
    navigate(`/study-room?conceptId=${currentConcept.id}`);
  }, [currentConcept, navigate]);

  const handleEvaluateExplanation = useCallback(async () => {
    if (!currentConcept || !explanationText.trim()) {
      return;
    }

    setEvaluatingExplanation(true);
    try {
      const response = await authFetch(`${API_URL}/concepts/${currentConcept.id}/evaluate-explanation/`, {
        method: 'POST',
        body: JSON.stringify({
          explanation: explanationText.trim(),
        }),
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.error || 'Failed to evaluate explanation');
      }

      setExplanationResult(data);
      toast({
        title: 'Explanation reviewed',
        description: 'Reasoning feedback is ready.',
      });
    } catch (error) {
      console.error('Evaluate explanation error:', error);
      toast({
        title: 'Explanation Error',
        description: error.message,
        variant: 'destructive',
      });
    } finally {
      setEvaluatingExplanation(false);
    }
  }, [authFetch, currentConcept, explanationText, toast]);

  const handleComplete = useCallback(async () => {
    if (!currentConcept) {
      return;
    }

    if (!currentConcept.completed) {
      const hasAnsweredEveryQuestion = quiz?.length > 0
        && quiz.every((question, index) => {
          const questionKey = getQuestionKey(question, index);
          return Boolean(assessmentAnswers[questionKey]);
        });

      if (hasAnsweredEveryQuestion && !assessmentSubmitted) {
        const submissionResult = await handleSubmitAssessment({ silent: true });
        if (!submissionResult) {
          return;
        }
      }

      await markConceptComplete(currentConcept.id);
      toast({
        title: 'Concept completed!',
        description: 'Loading next module...',
      });
    }

    closeNotesSession();
    resetConceptSessionState();
    window.scrollTo(0, 0);

    const currentChapterIndex = currentRoadmap.currentChapter || 0;
    const currentConceptIndex = currentRoadmap.currentConcept || 0;
    const chapters = currentRoadmap.course.chapters;
    const chapter = chapters[currentChapterIndex];

    let nextChapterIndex = currentChapterIndex;
    let nextConceptIndex = currentConceptIndex + 1;

    if (nextConceptIndex >= chapter.concepts.length) {
      nextChapterIndex = currentChapterIndex + 1;
      nextConceptIndex = 0;
    }

    if (nextChapterIndex >= chapters.length) {
      toast({
        title: 'Course Complete!',
        description: 'Congratulations!',
      });
      navigate('/roadmap');
      return;
    }

    await selectConcept(nextChapterIndex, nextConceptIndex);
  }, [
    assessmentAnswers,
    assessmentSubmitted,
    closeNotesSession,
    currentConcept,
    currentRoadmap,
    handleSubmitAssessment,
    markConceptComplete,
    navigate,
    quiz,
    resetConceptSessionState,
    selectConcept,
    toast,
  ]);

  if (!currentRoadmap) {
    return (
      <DashboardLayout>
        <div className="flex min-h-[60vh] flex-col items-center justify-center">
          <p className="mb-4 text-muted-foreground">No active course</p>
          <Button onClick={() => navigate('/onboarding')}>Get Started</Button>
        </div>
      </DashboardLayout>
    );
  }

  if (!currentConcept) {
    return (
      <DashboardLayout>
        <div className="flex min-h-[60vh] flex-col items-center justify-center">
          <CheckCircle2 className="mb-4 h-16 w-16 text-success" />
          <h2 className="mb-2 font-heading text-2xl font-bold">Course Completed!</h2>
          <p className="mb-6 text-muted-foreground">You've finished all the content.</p>
          <Button onClick={() => navigate('/progress')}>View Progress</Button>
        </div>
      </DashboardLayout>
    );
  }

  const videoId = extractYouTubeVideoId(currentConcept.videoUrl);
  const externalVideoUrl = videoId
    ? buildYouTubeWatchUrl(videoId)
    : currentConcept.videoUrl;
  const renderedNotes = notes || (hasGeneratedNotes(currentConcept) ? currentConcept.notes : null);
  const allQuestionsAnswered = quiz?.length > 0
    && quiz.every((question, index) => {
      const questionKey = getQuestionKey(question, index);
      return Boolean(assessmentAnswers[questionKey]);
    });
  const explanationWordCount = explanationText.trim()
    ? explanationText.trim().split(/\s+/).length
    : 0;

  return (
    <DashboardLayout>
      <div className="mx-auto max-w-4xl space-y-6">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="mb-1 text-sm text-muted-foreground">{currentChapter.title}</p>
              <h1 className="font-heading text-2xl font-bold">{currentConcept.title}</h1>
              <p className="text-muted-foreground">{currentConcept.description}</p>
            </div>
            <Button
              variant="outline"
              onClick={handleOpenStudyRoom}
              className="rounded-none border-2 border-black shadow-[4px_4px_0px_0px_#000]"
            >
              <Brain className="mr-2 h-4 w-4" />
              Open Focus Room
            </Button>
          </div>
        </motion.div>

        <Tabs value={currentTab} onValueChange={handleTabChange}>
          <TabsList className="grid h-auto w-full grid-cols-3 rounded-none border-2 border-black bg-white p-0">
            <TabsTrigger value="video" className="h-12 rounded-none border-r-2 border-black bg-transparent data-[state=active]:bg-black data-[state=active]:text-white">
              <PlayCircle className="mr-2 h-4 w-4" />
              Video
            </TabsTrigger>
            <TabsTrigger value="notes" className="h-12 rounded-none border-r-2 border-black bg-transparent data-[state=active]:bg-black data-[state=active]:text-white">
              <FileText className="mr-2 h-4 w-4" />
              Notes
            </TabsTrigger>
            <TabsTrigger value="assessment" className="h-12 rounded-none bg-transparent data-[state=active]:bg-black data-[state=active]:text-white">
              <CheckSquare className="mr-2 h-4 w-4" />
              Quiz
            </TabsTrigger>
          </TabsList>

          <TabsContent value="video" className="mt-4">
            <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
              <CardContent className="p-0">
                {videoId && !playerError ? (
                  <div className="relative aspect-video">
                    <div
                      ref={playerMountRef}
                      className="h-full w-full rounded-none border-2 border-black bg-black"
                    />
                    {!playerReady && (
                      <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/75 text-white">
                        <Loader2 className="h-8 w-8 animate-spin" />
                        <p className="text-sm">Loading video player...</p>
                      </div>
                    )}
                  </div>
                ) : currentConcept.videoUrl ? (
                  <div className="flex aspect-video flex-col items-center justify-center gap-4 bg-muted">
                    <PlayCircle className="h-16 w-16 text-muted-foreground" />
                    <p className="text-muted-foreground">
                      {playerError ? 'Interactive player unavailable' : 'Video cannot be embedded'}
                    </p>
                    <Button asChild>
                      <a href={externalVideoUrl} target="_blank" rel="noopener noreferrer">
                        <ExternalLink className="mr-2 h-4 w-4" />
                        Open in YouTube
                      </a>
                    </Button>
                  </div>
                ) : (
                  <div className="flex aspect-video items-center justify-center bg-muted">
                    <p className="text-muted-foreground">No video available</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="notes" className="mt-4">
            <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
              <CardContent
                ref={notesContainerRef}
                onScroll={handleNotesScroll}
                className="max-h-[70vh] overflow-y-auto p-6 prose prose-sm max-w-none"
              >
                {notesLoading ? (
                  <div className="flex flex-col items-center justify-center gap-4 py-12">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                    <p className="text-muted-foreground">Generating AI notes...</p>
                  </div>
                ) : renderedNotes ? (
                  <div className="prose prose-sm max-w-none dark:prose-invert">
                    <ReactMarkdown>{renderedNotes}</ReactMarkdown>
                  </div>
                ) : (
                  <div className="py-8 text-center">
                    <p className="mb-4 text-muted-foreground">Notes not generated yet</p>
                    <Button onClick={() => handleGenerateNotes(currentConcept.id)}>
                      <FileText className="mr-2 h-4 w-4" />
                      Generate Notes
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="assessment" className="mt-4">
            <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
              <CardHeader>
                <CardTitle>Knowledge Check</CardTitle>
              </CardHeader>
              <CardContent className="space-y-6">
                {quizLoading ? (
                  <div className="flex flex-col items-center justify-center gap-4 py-12">
                    <Loader2 className="h-8 w-8 animate-spin text-primary" />
                    <p className="text-muted-foreground">Generating AI quiz...</p>
                  </div>
                ) : quiz && quiz.length > 0 ? (
                  <>
                    {quiz.map((question, index) => {
                      const questionKey = getQuestionKey(question, index);
                      const selectedAnswer = assessmentAnswers[questionKey];
                      const isCorrect = selectedAnswer === question.correctAnswer;

                      return (
                        <div key={questionKey} className="space-y-3">
                          <p className="font-medium">
                            {index + 1}. {question.question}
                          </p>
                          <RadioGroup
                            value={selectedAnswer}
                            onValueChange={(value) => handleAnswerSelect(question, index, value)}
                            disabled={assessmentSubmitted || submittingAssessment}
                          >
                            {question.options?.map((option) => (
                              <div key={option} className="flex items-center space-x-2">
                                <RadioGroupItem value={option} id={`${questionKey}-${option}`} />
                                <Label htmlFor={`${questionKey}-${option}`} className="cursor-pointer">
                                  {option}
                                </Label>
                              </div>
                            ))}
                          </RadioGroup>
                          {showResults && selectedAnswer && (
                            <p className={`text-sm ${isCorrect ? 'text-green-600' : 'text-red-600'}`}>
                              {isCorrect ? 'Correct!' : `Correct answer: ${question.correctAnswer}`}
                            </p>
                          )}
                          {showResults && question.explanation && (
                            <p className="text-sm italic text-muted-foreground">{question.explanation}</p>
                          )}
                        </div>
                      );
                    })}

                    <Button
                      onClick={() => void handleSubmitAssessment()}
                      disabled={!allQuestionsAnswered || submittingAssessment || assessmentSubmitted}
                    >
                      {submittingAssessment ? (
                        <>
                          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                          Saving Results...
                        </>
                      ) : assessmentSubmitted ? 'Results Saved' : 'Submit Answers'}
                    </Button>
                  </>
                ) : (
                  <div className="py-8 text-center">
                    <p className="mb-4 text-muted-foreground">Quiz not generated yet</p>
                    <Button onClick={() => handleGenerateQuiz(currentConcept.id)}>
                      <CheckSquare className="mr-2 h-4 w-4" />
                      Generate Quiz
                    </Button>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        <Card className="rounded-none border-2 border-black shadow-[6px_6px_0px_0px_#000]">
          <CardHeader className="space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <CardTitle>Explain It In Your Own Words</CardTitle>
                <p className="mt-2 text-sm text-muted-foreground">
                  Write a short explanation of this concept. We&apos;ll review depth, accuracy, and transfer without blocking your progress.
                </p>
              </div>
              {explanationResult?.reasoning_level && (
                <Badge variant={getReasoningBadgeVariant(explanationResult.reasoning_level)}>
                  {formatReasoningLevel(explanationResult.reasoning_level)} Reasoning
                </Badge>
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <Textarea
              value={explanationText}
              onChange={(event) => {
                setExplanationText(event.target.value);
                if (explanationResult) {
                  setExplanationResult(null);
                }
              }}
              placeholder="Describe the core idea, how it works, and one example where you would use it."
              className="min-h-[180px] rounded-none border-2 border-black px-4 py-3 focus-visible:ring-0 focus-visible:ring-offset-0"
            />

            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">
                {explanationWordCount} words
              </p>
              <Button
                onClick={() => void handleEvaluateExplanation()}
                disabled={!explanationText.trim() || evaluatingExplanation}
                className="rounded-none border-2 border-black bg-black text-white shadow-[4px_4px_0px_0px_#000] transition-all hover:translate-x-[4px] hover:translate-y-[4px] hover:bg-black/90 hover:shadow-none"
              >
                {evaluatingExplanation ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Reviewing...
                  </>
                ) : (
                  <>
                    <Brain className="mr-2 h-4 w-4" />
                    Evaluate Explanation
                  </>
                )}
              </Button>
            </div>

            {explanationResult && (
              <div className="space-y-4">
                <div className="grid gap-3 md:grid-cols-3">
                  <div className="rounded-none border-2 border-black bg-white p-4">
                    <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Depth</p>
                    <p className="mt-2 text-2xl font-bold">{explanationResult.depth_score}/10</p>
                  </div>
                  <div className="rounded-none border-2 border-black bg-white p-4">
                    <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Accuracy</p>
                    <p className="mt-2 text-2xl font-bold">{explanationResult.accuracy_score}/10</p>
                  </div>
                  <div className="rounded-none border-2 border-black bg-white p-4">
                    <p className="text-xs uppercase tracking-[0.2em] text-muted-foreground">Transfer</p>
                    <p className="mt-2 text-2xl font-bold">{explanationResult.transfer_score}/10</p>
                  </div>
                </div>

                <div className="rounded-none border-2 border-black bg-muted/20 p-4">
                  <p className="font-medium">Feedback</p>
                  <p className="mt-2 text-sm text-muted-foreground">{explanationResult.feedback}</p>
                </div>

                {Array.isArray(explanationResult.missing_gaps) && explanationResult.missing_gaps.length > 0 && (
                  <div className="rounded-none border-2 border-black bg-white p-4">
                    <p className="font-medium">Tighten Next</p>
                    <ul className="mt-2 list-disc space-y-2 pl-5 text-sm text-muted-foreground">
                      {explanationResult.missing_gaps.map((gap, index) => (
                        <li key={`${gap}-${index}`}>{gap}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        <div className="flex justify-between">
          <Button
            variant="outline"
            onClick={() => navigate('/roadmap')}
            className="rounded-none border-2 border-black bg-white shadow-[4px_4px_0px_0px_#000] transition-all hover:translate-x-[4px] hover:translate-y-[4px] hover:shadow-none"
          >
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Roadmap
          </Button>
          <Button
            onClick={() => void handleComplete()}
            className="rounded-none border-2 border-black bg-black text-white shadow-[4px_4px_0px_0px_#000] transition-all hover:translate-x-[4px] hover:translate-y-[4px] hover:bg-black/90 hover:shadow-none"
          >
            {currentConcept.completed ? 'Next Lesson' : 'Mark as Complete'}
            <CheckCircle2 className="ml-2 h-4 w-4" />
          </Button>
        </div>
      </div>
    </DashboardLayout>
  );
}
