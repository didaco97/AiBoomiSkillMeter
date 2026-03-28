import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useAuth } from '@/contexts/AuthContext';
import { PublicLayout } from '@/components/layout/PublicLayout';
import { Loader2 } from 'lucide-react';
import { useToast } from '@/hooks/use-toast';
import { motion } from 'framer-motion';
import { AnimatedCar } from '@/components/ui/animated-car';

export default function Signup() {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const { signup } = useAuth();
  const navigate = useNavigate();
  const { toast } = useToast();
  const [searchParams] = useSearchParams();

  // Check if signing up as mentor
  const isMentorSignup = searchParams.get('role') === 'mentor';

  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsLoading(true);

    // Pass isMentorSignup flag to signup function
    const success = await signup(name, email, password, isMentorSignup);

    if (success) {
      if (isMentorSignup) {
        toast({ title: 'Mentor account created!', description: 'Welcome to your Mentor Studio.' });
        navigate('/mentor/dashboard');
      } else {
        toast({ title: 'Account created!', description: 'Let\'s set up your learning journey.' });
        navigate('/onboarding');
      }
    } else {
      toast({ title: 'Error', description: 'Failed to create account.', variant: 'destructive' });
    }
    setIsLoading(false);
  };

  return (
    <PublicLayout showFooter={false}>
      <div className="relative flex flex-col lg:flex-row min-h-[calc(100vh-4rem)] p-4 lg:p-8 gap-8 max-w-7xl mx-auto w-full overflow-hidden">
        {/* Geometric accent blocks */}
        <div className="absolute top-10 left-4 md:left-10 w-24 h-24 bg-highlight opacity-30 z-0 hidden md:block" />
        <div className="absolute bottom-20 right-4 md:right-16 w-32 h-32 border-8 border-primary opacity-20 z-0 hidden md:block" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-primary opacity-5 rounded-full blur-3xl z-0 pointer-events-none" />

        {/* Left Side: Form */}
        <div className="flex-1 flex items-center justify-center w-full relative z-10">
          <motion.div
            initial={{ opacity: 0, x: -50 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ type: "spring", stiffness: 100, damping: 15, duration: 0.8 }}
            className="w-full max-w-md group"
          >
            <Card className="rounded-none border-4 border-black shadow-[8px_8px_0px_0px_#000] focus-within:shadow-[12px_12px_0px_0px_#000] transition-shadow duration-300">
            <CardHeader className="text-center">
              <CardTitle className="font-heading font-black text-3xl">Create your account</CardTitle>
              <CardDescription className="text-base text-muted-foreground font-medium">Start your personalized learning journey today</CardDescription>
            </CardHeader>
            <CardContent>
              <motion.form 
                onSubmit={handleSubmit} 
                className="space-y-6"
                initial="hidden"
                animate="visible"
                variants={{
                  hidden: { opacity: 0 },
                  visible: { opacity: 1, transition: { staggerChildren: 0.1 } }
                }}
              >
                <motion.div variants={{ hidden: { opacity: 0, y: 10 }, visible: { opacity: 1, y: 0 } }} className="space-y-2">
                  <Label htmlFor="name" className="font-bold text-sm uppercase tracking-wide">Full Name</Label>
                  <Input
                    id="name"
                    placeholder="John Doe"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    required
                    className="h-12 text-base rounded-none border-2 border-black shadow-[4px_4px_0px_0px_#000] focus:shadow-none focus:translate-x-[2px] focus:translate-y-[2px] transition-all focus-visible:ring-offset-0 focus-visible:ring-0"
                  />
                </motion.div>
                <motion.div variants={{ hidden: { opacity: 0, y: 10 }, visible: { opacity: 1, y: 0 } }} className="space-y-2">
                  <Label htmlFor="email" className="font-bold text-sm uppercase tracking-wide">Email</Label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="you@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    className="h-12 text-base rounded-none border-2 border-black shadow-[4px_4px_0px_0px_#000] focus:shadow-none focus:translate-x-[2px] focus:translate-y-[2px] transition-all focus-visible:ring-offset-0 focus-visible:ring-0"
                  />
                </motion.div>
                <motion.div variants={{ hidden: { opacity: 0, y: 10 }, visible: { opacity: 1, y: 0 } }} className="space-y-2">
                  <Label htmlFor="password" className="font-bold text-sm uppercase tracking-wide">Password</Label>
                  <Input
                    id="password"
                    type="password"
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                    minLength={6}
                    className="h-12 text-base rounded-none border-2 border-black shadow-[4px_4px_0px_0px_#000] focus:shadow-none focus:translate-x-[2px] focus:translate-y-[2px] transition-all focus-visible:ring-offset-0 focus-visible:ring-0"
                  />
                </motion.div>
                <motion.div variants={{ hidden: { opacity: 0, y: 10 }, visible: { opacity: 1, y: 0 } }}>
                  <Button
                    type="submit"
                    className="w-full h-14 text-base font-display font-bold rounded-none border-2 border-black shadow-[4px_4px_0px_0px_#000] active:translate-x-[2px] active:translate-y-[2px] active:shadow-none transition-all hover:bg-highlight hover:text-foreground"
                    disabled={isLoading}
                  >
                    {isLoading && <Loader2 className="mr-2 h-5 w-5 animate-spin" />}
                    Create Account
                  </Button>
                </motion.div>
              </motion.form>
              <div className="mt-8 text-center text-sm font-medium">
                <span className="text-muted-foreground mr-1">Already have an account? </span>
                <Link to="/login" className="text-primary hover:text-primary/80 transition-colors underline decoration-2 underline-offset-4 decoration-primary/30 hover:decoration-primary">Log in</Link>
              </div>
            </CardContent>
          </Card>
        </motion.div>
        </div>

        {/* Right Side: Animated Video Card */}
        <div className="hidden lg:flex flex-1 items-center justify-center p-4 relative z-10 w-full perspective-1000">
          <motion.div
            initial={{ opacity: 0, x: 50 }}
            animate={{ 
              opacity: 1, 
              x: 0,
              y: [0, -10, 0],
            }}
            transition={{ 
              opacity: { type: "spring", stiffness: 100, damping: 15, duration: 0.8 },
              x: { type: "spring", stiffness: 100, damping: 15, duration: 0.8 },
              y: { repeat: Infinity, duration: 4, ease: "easeInOut", delay: 0.8 } 
            }}
            whileHover={{ scale: 1.02, rotateZ: 1, rotateY: -2, zIndex: 20 }}
            className="w-full rounded-none border-4 border-black shadow-[8px_8px_0px_0px_#000] overflow-hidden bg-muted cursor-crosshair will-change-transform"
          >
            <video
              autoPlay
              loop
              muted
              playsInline
              className="w-full h-auto block"
              style={{ filter: 'contrast(1.05) brightness(1.08) saturate(0.95)' }}
            >
              <source src="/loginAnimation.mp4" type="video/mp4" />
            </video>
          </motion.div>
        </div>
      </div>
      <AnimatedCar />
    </PublicLayout>
  );
}
