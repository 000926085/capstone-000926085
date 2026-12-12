import { useState, useEffect } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'

import styles from  "./AdminNavbar.module.css"

export default function AdminNavbar({role}) {
    let navigate = useNavigate();
    const handleLogout = () => {
        sessionStorage.removeItem('admin_token');
        sessionStorage.removeItem('admin_username');
        sessionStorage.removeItem('admin_role_id');
        sessionStorage.removeItem('require_password_change');
        navigate('/login', { replace: true });
    };

    let location = useLocation();
    const isActive = (path) => location.pathname === path;
    
    return (
        <div className={styles['nav-links']}>
                <span  className={`${styles['nav-item']} ${isActive('/admin-dashboard') ? styles['active'] : ''}`} onClick={() => navigate('/admin-dashboard')}>
                    Dashboard
                </span>
                <span className={styles['divider']}>|</span>
                
                <span className={`${styles['nav-item']} ${isActive('/admin-anime-management') ? styles['active'] : ''}`} onClick={() => navigate('/admin-anime-management')} data-testid="anime-management">
                    Anime Management
                </span>
                <span className={styles['divider']}>|</span>
                
                <span className={`${styles['nav-item']} ${isActive('/admin-user-directory') ? styles['active'] : ''}`} onClick={() => navigate('/admin-user-directory')}>
                    User Directory
                </span>

                {role === '1' && (
                    <>
                        <span className={styles['divider']}>|</span>
                        <span className={`${styles['nav-item']} ${isActive('/admin-setup') ? styles['active'] : ''}`} onClick={() => navigate('/admin-setup')} data-testid="admin-setup">
                            Admin Setup
                        </span>
                    </>
                )}

                <span className={styles['divider']}>|</span>
                <span className={`${styles['nav-item']}`} onClick={handleLogout} data-testid="logout-span">
                    Logout
                </span>
            </div>
    )
}