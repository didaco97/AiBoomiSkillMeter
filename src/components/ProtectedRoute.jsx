import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { getDefaultDashboardRoute } from '@/lib/authRoutes';

export default function ProtectedRoute({ children, mentorOnly = false, redirectMentorTo = '' }) {
    const { user, isLoading } = useAuth();
    const location = useLocation();

    if (isLoading) {
        return <div className="min-h-screen flex items-center justify-center">Loading...</div>;
    }

    if (!user) {
        return <Navigate to="/login" state={{ from: location }} replace />;
    }

    if (mentorOnly && !user.isMentor) {
        return <Navigate to={getDefaultDashboardRoute(user)} replace />;
    }

    if (redirectMentorTo && user.isMentor) {
        return <Navigate to={redirectMentorTo} replace />;
    }

    return children;
}
