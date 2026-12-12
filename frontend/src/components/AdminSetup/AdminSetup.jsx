import { useState } from 'react';
import { useCreateAdmin } from '../../hooks/useCreateAdmin';
import { useFetchLockedAdmins } from '../../hooks/useFetchLockedAdmins';

export default function AdminSetup() {
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const { createAccount, loading, error, successMessage } = useCreateAdmin();
    const { admins, fa_loading, fa_error, unlockAdmin, unlockingId } = useFetchLockedAdmins();

    const handleSubmit = async (e) => {
        e.preventDefault();
        
        const success = await createAccount(username, password, 2);
        if (success) {
            setUsername('');
            setPassword('');
        }
    };

    return (
        <>
            <form onSubmit={handleSubmit} style={{margin: '8px'}}>
                <h2 style={{color: 'black'}}>Create New Admin Account</h2>
                <label>Username
                    <input
                        type="text"
                        value={username}
                        onChange={(e) => setUsername(e.target.value)}
                        placeholder="Username"
                        required
                    />
                </label>
                <label>
                    Password
                    <input
                        type="password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="••••••••"
                        required
                    />
                </label>

                {error && <div style={{ color: 'red', marginBottom: '4px' }}>{error}</div>}
                {successMessage && <div style={{ color: 'green' }}>{successMessage}</div>}

                <button type="submit" disabled={loading}>
                    {loading ? 'Creating...' : 'Create Account'}
                </button>
            </form>

            <form style={{ margin: '8px' }}>
                <h2 style={{ color: 'black' }}>Unlock Admin Accounts</h2>
                {fa_loading && <p>Loading locked admins...</p>}
                {fa_error && <div style={{ color: 'red', marginBottom: '4px' }}>{fa_error}</div>}
                {admins.length > 0 ? (
                    <ul style={{ listStyle: 'none', padding: 0 }}>
                        {admins.map((admin) => (
                            <li
                                key={admin.account_id}
                                style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}
                            >
                                <span>{admin.username}</span>
                                <button
                                    type="button"
                                    onClick={() => unlockAdmin(admin.account_id)}
                                    disabled={unlockingId === admin.account_id}
                                    style={{
                                        width: 'auto',
                                        padding: '4px 10px',
                                        fontSize: '0.85rem',
                                        lineHeight: 1.2,
                                        borderRadius: '6px',
                                    }}
                                >
                                    {unlockingId === admin.account_id ? 'Unlocking...' : 'Unlock'}
                                </button>
                            </li>
                        ))}
                    </ul>
                ) : (
                    !fa_loading && <p>No locked admins found.</p>
                )}
            </form>
        </>
    );
}