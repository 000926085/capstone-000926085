import React from 'react';
import { Navigate } from 'react-router-dom';

export default function ProtectedRoute({ children }) {
    const token = sessionStorage.getItem('admin_token');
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

    return children;
}