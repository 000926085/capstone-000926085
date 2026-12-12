import { Navigate } from 'react-router-dom';

export default function DirectorRoute({ children }) {
    const token = sessionStorage.getItem('admin_token');
    const roleId = sessionStorage.getItem('admin_role_id');
    const requirePasswordChange = sessionStorage.getItem('require_password_change') === 'true';
    const username = sessionStorage.getItem('admin_username');

    if (!token) {
        return <Navigate to="/login" replace />;
    }

    if (requirePasswordChange) {
        return (
            <Navigate
                to="/admin-setpassword"
                replace
                state={{ canChangePassword: true, username }}
            />
        );
    }

    if (roleId !== '1') {
        return <Navigate to="/admin-dashboard" replace />;
    }

    return children;
}