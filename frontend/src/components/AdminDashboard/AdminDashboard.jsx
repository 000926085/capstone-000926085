import { useNavigate } from 'react-router-dom';

import { useFetchAdminDashboard } from '../../hooks/useFetchAdminDashboard';

import styles from './AdminDashboard.module.css';

export default function AdminDashboard() {
    const { users, anime, apiRes, timestamp, loading, error } = useFetchAdminDashboard();

    const navigate = useNavigate();
    const handleLogout = () => {
        sessionStorage.removeItem('admin_token');
        sessionStorage.removeItem('admin_username');
        sessionStorage.removeItem('admin_role_id');
        navigate('/login', { replace: true });
    };

    const lastUpdated = timestamp
    ? new Date(timestamp)
    : null;

    if (loading) { return; }
    
    return (
        <div className={styles['dashboard-container']}>
            <div className={styles['overview-container']}>
                <h1 className={styles['overview-title']}>Overview</h1>
                {lastUpdated && (
                    <div className={styles['timestamp-container']}>
                        <p className={styles['subtitle']}>
                            Last Updated: {lastUpdated.toLocaleString()}
                        </p>
                    </div>
                )}
            </div>

            <div className={styles['card-container']}>
                <div className={`${styles['status-card']} ${styles['anime-card']}`}>
                    <h2 className={styles['card-title']}>Total Anime: {anime}</h2>
                    <p className={styles['card-description']}>
                        Anime titles available in the database.
                    </p>
                </div>

                <div className={`${styles['status-card']} ${styles['users-card']}`}>
                    <h2 className={styles['card-title']}>Total Users: {users.length}</h2>
                    <p className={styles['card-description']}>
                        Users within the database.
                    </p>
                </div>

                <div className={`${styles['status-card']} ${styles['api-card']}`}>
                    <h2 className={styles['card-title']}>API Status: {apiRes}</h2>
                    <p className={styles['card-description']}>
                        Connection to the AniList API.
                    </p>
                </div>
            </div>

            <div className={styles['actions-container']}>
                <button
                    type="button"
                    className={styles['logout-button']}
                    onClick={handleLogout}
                    data-testid="logout"
                >
                    Logout
                </button>
            </div>
        </div>
    );
}