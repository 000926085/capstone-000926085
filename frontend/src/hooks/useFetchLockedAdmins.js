import { useState, useEffect } from 'react';
import { API_URL } from '../constants/anime';

export function useFetchLockedAdmins() {
    const [admins, setAdmins] = useState([]);
    const [fa_loading, setFaLoading] = useState(false);
    const [fa_error, setFaError] = useState('');
    const [unlockingId, setUnlockingId] = useState(null);
    
    useEffect(() => {
        const fetchAdmins = async () => {
            try {
                const token = sessionStorage.getItem('admin_token');
                const response = await fetch(`${API_URL}/api/fetch-locked-admins`, {
                    method: 'GET',
                    headers: {
                        'Content-Type': 'application/json',
                        ...(token ? { 'Authorization': `Bearer ${token}` } : {})
                    },
                });

                if (!response.ok) {
                    const errorData = await response.json().catch(() => ({}));
                    throw new Error(errorData.detail || 'Failed to fetch admins.');
                }

                const data = await response.json();
                if (data) { setAdmins(data.admins || []); }
            } catch (err) {
                setFaLoading(err.message);
            } finally {
                setFaError(false);
            }
        }

        fetchAdmins();
    }, []);

    const unlockAdmin = async (accountId) => {
        setUnlockingId(accountId);
        setFaError('');
        try {
            const token = sessionStorage.getItem('admin_token');
            const response = await fetch(`${API_URL}/api/unlock-admin`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    ...(token ? { 'Authorization': `Bearer ${token}` } : {})
                },
                body: JSON.stringify({ account_id: accountId }),
            });

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || 'Failed to unlock admin.');
            }

            setAdmins((prev) => prev.filter((admin) => admin.account_id !== accountId));
        } catch (err) {
            setFaError(err.message);
        } finally {
            setUnlockingId(null);
        }
    };

    return { admins, fa_loading, fa_error, unlockAdmin, unlockingId };
}