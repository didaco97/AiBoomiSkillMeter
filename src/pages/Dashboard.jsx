import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  BookOpen,
  Brain,
  CheckSquare,
  FileText,
  Flame,
  PlayCircle,
  PlusCircle,
  Sparkles,
  Trophy,
} from 'lucide-react';
import { DashboardLayout } from '@/components/layout/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Counter } from '@/components/ui/counter';
import { Progress } from '@/components/ui/progress';
import { ContributionGraph } from '@/components/dashboard/ContributionGraph';
import { useAuth } from '@/contexts/AuthContext';
import { useLearning } from '@/contexts/LearningContext';
import { handleCourseThumbnailError, resolveCourseThumbnail } from '@/lib/courseArtwork';

const heroVariants = {
  hidden: { opacity: 0, y: 28 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.55, ease: [0.22, 1, 0.36, 1] },
  },
};

const sectionVariants = {
  hidden: { opacity: 0, y: 22 },
  show: (delay = 0) => ({
    opacity: 1,
    y: 0,
    transition: { duration: 0.45, delay, ease: [0.22, 1, 0.36, 1] },
  }),
};

function LiveIcon({ icon: Icon, color, animation, duration = 2.8, className = '' }) {
  return (
    <motion.div
      className={`flex h-12 w-12 items-center justify-center border border-black bg-white ${color} ${className}`}
      animate={animation}
      transition={{ duration, repeat: Infinity, ease: 'easeInOut' }}
    >
      <Icon className="h-5 w-5" />
    </motion.div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();
  const { currentRoadmap, roadmaps, setCurrentRoadmap, userProgress, todaysTasks } = useLearning();
  const navigate = useNavigate();
  const taskIcons = { video: PlayCircle, notes: FileText, assessment: CheckSquare, recall: Brain };
  const firstName = user?.name?.split(' ')[0] || 'Learner';

  const stats = userProgress || {
    currentStreak: 0,
    averageScore: 0,
    totalMinutesLearned: 0,
    totalCoursesEnrolled: 0,
  };

  const taskList = todaysTasks || [];
  const statCards = [
    {
      icon: Flame,
      label: 'Day Streak',
      value: stats.currentStreak,
      prefix: '',
      color: 'text-secondary',
      glow: 'from-secondary/40 via-secondary/10 to-transparent',
      animation: { rotate: [0, -8, 10, -4, 0], scale: [1, 1.08, 1] },
      duration: 2.6,
    },
    {
      icon: Trophy,
      label: 'Your Rank',
      value: stats.rank || 5,
      prefix: '#',
      color: 'text-primary',
      glow: 'from-primary/30 via-primary/10 to-transparent',
      animation: { y: [0, -4, 0], rotate: [0, 4, -4, 0] },
      duration: 3,
    },
    {
      icon: BookOpen,
      label: 'Minutes Learned',
      value: stats.totalMinutesLearned,
      prefix: '',
      color: 'text-primary',
      glow: 'from-primary/25 via-highlight/15 to-transparent',
      animation: { rotate: [0, -8, 0, 8, 0], scale: [1, 1.04, 1] },
      duration: 3.2,
    },
    {
      icon: CheckSquare,
      label: 'Courses',
      value: stats.totalCoursesEnrolled,
      prefix: '',
      color: 'text-verdict-pass',
      glow: 'from-verdict-pass/30 via-verdict-pass/10 to-transparent',
      animation: { scale: [1, 1.08, 1], rotate: [0, -4, 4, 0] },
      duration: 2.9,
    },
  ];

  return (
    <DashboardLayout>
      <div className="relative space-y-8 overflow-hidden">
        <div className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-72 bg-[radial-gradient(circle_at_top_left,_hsl(var(--primary)/0.16),_transparent_42%),radial-gradient(circle_at_top_right,_hsl(var(--secondary)/0.12),_transparent_30%)]" />
        <motion.div
          aria-hidden="true"
          className="pointer-events-none absolute -right-16 top-10 -z-10 h-36 w-36 border-2 border-black/10 bg-primary/10"
          animate={{ y: [0, -16, 0], rotate: [0, 6, 0] }}
          transition={{ duration: 7, repeat: Infinity, ease: 'easeInOut' }}
        />
        <motion.div
          aria-hidden="true"
          className="pointer-events-none absolute left-1/3 top-64 -z-10 h-20 w-20 rounded-full border border-black/10 bg-secondary/20 blur-[1px]"
          animate={{ y: [0, 18, 0], x: [0, 6, 0] }}
          transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut', delay: 0.5 }}
        />

        <motion.div variants={heroVariants} initial="hidden" animate="show" className="relative">
          <div className="inline-flex items-center gap-2 border border-black bg-white/80 px-3 py-1 text-xs font-semibold uppercase tracking-[0.24em] text-muted-foreground backdrop-blur">
            <motion.span
              className="h-2 w-2 rounded-full bg-verdict-pass"
              animate={{ scale: [1, 1.45, 1], opacity: [0.6, 1, 0.6] }}
              transition={{ duration: 2.2, repeat: Infinity, ease: 'easeInOut' }}
            />
            Live learning pulse
          </div>
          <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
            <div>
              <h1 className="font-heading text-3xl font-bold md:text-5xl">Welcome back, {firstName}</h1>
              <p className="mt-2 max-w-2xl text-base text-muted-foreground md:text-lg">
                Continue your learning journey with live momentum, quick wins, and your next lesson ready to go.
              </p>
            </div>
            <motion.div
              className="flex items-center gap-3 border-2 border-black bg-white px-4 py-3 shadow-[6px_6px_0px_0px_#000]"
              animate={{ y: [0, -4, 0] }}
              transition={{ duration: 3.6, repeat: Infinity, ease: 'easeInOut' }}
            >
              <Sparkles className="h-5 w-5 text-secondary" />
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.18em] text-muted-foreground">Focus Mode</p>
                <p className="font-semibold">You are on a {stats.currentStreak || 0}-day streak</p>
              </div>
            </motion.div>
          </div>
        </motion.div>

        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {statCards.map((stat, i) => (
            <motion.div
              key={stat.label}
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.12 + i * 0.08, duration: 0.45 }}
              whileHover={{ y: -6 }}
              className="group"
            >
              <Card className="relative overflow-hidden rounded-none border-2 border-black bg-white/90 shadow-[6px_6px_0px_0px_#000] transition-all duration-300 group-hover:shadow-[10px_10px_0px_0px_#000]">
                <div className={`pointer-events-none absolute inset-0 bg-gradient-to-br ${stat.glow} opacity-0 transition-opacity duration-300 group-hover:opacity-100`} />
                <motion.div
                  className="pointer-events-none absolute -right-6 -top-6 h-16 w-16 rounded-full bg-white/30 blur-xl"
                  animate={{ scale: [1, 1.3, 1], opacity: [0.15, 0.3, 0.15] }}
                  transition={{ duration: 3.2 + i * 0.4, repeat: Infinity, ease: 'easeInOut' }}
                />
                <CardContent className="relative flex items-center gap-3 p-4">
                  <LiveIcon icon={stat.icon} color={stat.color} animation={stat.animation} duration={stat.duration} />
                  <div>
                    <p className="text-2xl font-bold tabular-nums">
                      {stat.prefix}
                      <Counter value={Number(stat.value) || 0} />
                    </p>
                    <p className="text-xs font-medium text-muted-foreground">{stat.label}</p>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          <motion.div custom={0.18} variants={sectionVariants} initial="hidden" animate="show" className="lg:col-span-2">
            <Card className="relative overflow-hidden rounded-none border-2 border-black bg-white/95 shadow-[6px_6px_0px_0px_#000]">
              <motion.div
                className="pointer-events-none absolute inset-y-0 left-0 w-24 bg-gradient-to-r from-primary/10 to-transparent"
                animate={{ x: ['-120%', '480%'] }}
                transition={{ duration: 5.5, repeat: Infinity, ease: 'linear', repeatDelay: 1.2 }}
              />
              <CardHeader>
                <CardTitle>Current Course</CardTitle>
                <CardDescription>Pick up where you left off</CardDescription>
              </CardHeader>
              <CardContent>
                {currentRoadmap ? (
                  <div className="space-y-4">
                    <div className="flex items-start gap-4">
                      <motion.div whileHover={{ rotate: -2, scale: 1.03 }} className="relative overflow-hidden border border-black">
                        <img
                          src={resolveCourseThumbnail(
                            currentRoadmap.course?.thumbnail,
                            currentRoadmap.course?.title
                          )}
                          alt={currentRoadmap.course?.title}
                          data-course-title={currentRoadmap.course?.title}
                          onError={handleCourseThumbnailError}
                          className="h-16 w-24 object-cover"
                        />
                        <motion.div
                          className="pointer-events-none absolute inset-y-0 -left-8 w-8 bg-white/50"
                          animate={{ x: ['0%', '520%'] }}
                          transition={{ duration: 2.8, repeat: Infinity, ease: 'easeInOut', repeatDelay: 1.8 }}
                        />
                      </motion.div>
                      <div className="flex-1">
                        <h3 className="font-heading font-semibold">{currentRoadmap.course?.title}</h3>
                        <p className="line-clamp-1 text-sm text-muted-foreground">{currentRoadmap.course?.description}</p>
                      </div>
                    </div>
                    <div>
                      <div className="mb-2 flex justify-between text-sm">
                        <span className="text-muted-foreground">Progress</span>
                        <span className="font-medium">{currentRoadmap.progress}%</span>
                      </div>
                      <div className="relative overflow-hidden">
                        <Progress value={currentRoadmap.progress} className="h-2 rounded-none border border-black bg-primary/10" />
                        <motion.div
                          className="pointer-events-none absolute inset-y-0 left-0 w-16 bg-gradient-to-r from-transparent via-white/70 to-transparent"
                          animate={{ x: ['-140%', '900%'] }}
                          transition={{ duration: 2.4, repeat: Infinity, ease: 'easeInOut', repeatDelay: 0.8 }}
                        />
                      </div>
                    </div>
                    <motion.div
                      animate={{ y: [0, -2, 0] }}
                      transition={{ duration: 2.4, repeat: Infinity, ease: 'easeInOut' }}
                    >
                      <Button onClick={() => navigate('/learn')} className="btn-neural h-12 w-full rounded-none">
                        Continue Learning <ArrowRight className="ml-2 h-4 w-4" />
                      </Button>
                    </motion.div>
                  </div>
                ) : (
                  <div className="py-8 text-center">
                    <p className="mb-4 text-muted-foreground">No active course. Start your learning journey!</p>
                    <Button onClick={() => navigate('/onboarding')} className="rounded-none">Get Started</Button>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>

          <motion.div custom={0.24} variants={sectionVariants} initial="hidden" animate="show">
            <Card className="rounded-none border-2 border-black bg-white/95 shadow-[6px_6px_0px_0px_#000]">
              <CardHeader>
                <CardTitle>Today's Tasks</CardTitle>
                <CardDescription>Complete these to maintain your streak</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {taskList.length > 0 ? taskList.map((task) => {
                  const taskType = task.taskType || task.type;
                  const Icon = taskIcons[taskType] || CheckSquare;

                  return (
                    <motion.div
                      key={task.id}
                      whileHover={{ x: 6 }}
                      className="group flex cursor-pointer items-center gap-3 border border-transparent p-3 transition-all hover:border-black hover:bg-primary/5"
                      onClick={() => navigate(taskType === 'recall' ? '/cognitive' : '/learn')}
                    >
                      <motion.div
                        animate={{
                          scale: [1, 1.08, 1],
                          rotate: taskType === 'recall' ? [0, -8, 8, 0] : [0, -4, 4, 0],
                        }}
                        transition={{ duration: 2.4, repeat: Infinity, ease: 'easeInOut' }}
                      >
                        <Icon className="h-5 w-5 text-primary" />
                      </motion.div>
                      <span className="flex-1 text-sm font-medium">{task.title}</span>
                      <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100" />
                    </motion.div>
                  );
                }) : (
                  <motion.div
                    className="flex flex-col items-center justify-center py-8 text-center"
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                  >
                    <motion.div
                      className="mb-3 flex h-14 w-14 items-center justify-center rounded-full border-2 border-black bg-verdict-pass/10"
                      animate={{ scale: [1, 1.08, 1] }}
                      transition={{ duration: 2.2, repeat: Infinity, ease: 'easeInOut' }}
                    >
                      <CheckSquare className="h-6 w-6 text-verdict-pass" />
                    </motion.div>
                    <p className="text-sm font-semibold">All caught up.</p>
                    <p className="text-xs text-muted-foreground">Your streak is protected for today.</p>
                  </motion.div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </div>

        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.28 }}>
          <ContributionGraph />
        </motion.div>

        <motion.div custom={0.32} variants={sectionVariants} initial="hidden" animate="show">
          <Card className="mb-8 rounded-none border-2 border-black bg-white/95 shadow-[6px_6px_0px_0px_#000]">
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>My Courses</CardTitle>
                <CardDescription>All your enrolled courses</CardDescription>
              </div>
              <Button
                onClick={() => navigate('/onboarding')}
                variant="outline"
                size="sm"
                className="rounded-none border-black shadow-brutal-sm transition-all hover:bg-primary hover:text-white hover:shadow-brutal"
              >
                <PlusCircle className="mr-2 h-4 w-4" />
                New Course
              </Button>
            </CardHeader>
            <CardContent>
              {roadmaps && roadmaps.length > 0 ? (
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {roadmaps.map((roadmap) => (
                    <motion.div
                      key={roadmap.id}
                      initial={{ opacity: 0, scale: 0.95 }}
                      animate={{ opacity: 1, scale: 1 }}
                      whileHover={{ scale: 1.02, y: -4 }}
                      onClick={() => setCurrentRoadmap(roadmap)}
                      className={`relative cursor-pointer overflow-hidden border-2 p-4 transition-all ${
                        currentRoadmap?.id === roadmap.id
                          ? 'border-black bg-black text-white shadow-[6px_6px_0px_0px_#000]'
                          : 'border-muted bg-white hover:border-black hover:shadow-[6px_6px_0px_0px_#000]'
                      }`}
                    >
                      {currentRoadmap?.id === roadmap.id && (
                        <motion.div
                          className="pointer-events-none absolute inset-y-0 left-0 w-16 bg-gradient-to-r from-white/20 to-transparent"
                          animate={{ x: ['-120%', '420%'] }}
                          transition={{ duration: 2.8, repeat: Infinity, ease: 'easeInOut' }}
                        />
                      )}
                      <div className="flex items-start gap-3">
                        <img
                          src={resolveCourseThumbnail(
                            roadmap.course?.thumbnail,
                            roadmap.course?.title
                          )}
                          alt={roadmap.course?.title}
                          data-course-title={roadmap.course?.title}
                          onError={handleCourseThumbnailError}
                          className="h-12 w-16 object-cover border border-current"
                        />
                        <div className="min-w-0 flex-1">
                          <h4 className="truncate text-sm font-bold">{roadmap.course?.title}</h4>
                          <p className={`text-xs capitalize ${currentRoadmap?.id === roadmap.id ? 'text-gray-300' : 'text-muted-foreground'}`}>
                            {roadmap.course?.difficulty}
                          </p>
                        </div>
                      </div>
                      <div className="mt-3">
                        <div className="mb-1 flex justify-between text-xs">
                          <span className={currentRoadmap?.id === roadmap.id ? 'text-gray-300' : 'text-muted-foreground'}>Progress</span>
                          <span className="font-bold">{roadmap.progress || 0}%</span>
                        </div>
                        <Progress
                          value={roadmap.progress || 0}
                          className={`h-1.5 rounded-none border ${currentRoadmap?.id === roadmap.id ? 'border-white bg-gray-800' : 'border-black'}`}
                        />
                      </div>
                      {currentRoadmap?.id === roadmap.id && (
                        <div className="mt-2 text-xs font-bold text-white">Active</div>
                      )}
                    </motion.div>
                  ))}
                </div>
              ) : (
                <div className="py-8 text-center">
                  <BookOpen className="mx-auto mb-4 h-12 w-12 text-muted-foreground" />
                  <p className="mb-4 text-muted-foreground">No courses yet. Start your first learning journey!</p>
                  <Button onClick={() => navigate('/onboarding')} className="rounded-none">
                    <PlusCircle className="mr-2 h-4 w-4" />
                    Create First Course
                  </Button>
                </div>
              )}
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </DashboardLayout>
  );
}
