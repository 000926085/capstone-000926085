import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom'
import { useFetchAllAnime } from '../../hooks/useFetchAllAnime';

import styles from './AdminAnimeManagement.module.css';

export default function AdminAnimeManagement() {
    const { anime, loading, error } = useFetchAllAnime();
    const [searchTerm, setSearchTerm] = useState('');
    const sortedAnime = useMemo(() => {
        return [...(anime || [])].sort((a, b) => {
            const titleA = a.title?.romaji || a.title?.english || '';
            const titleB = b.title?.romaji || b.title?.english || '';
            return titleA.localeCompare(titleB);
        });
    }, [anime]);

    const filteredAnime = useMemo(() => {
        const query = searchTerm.trim().toLowerCase();
        if (!query) return sortedAnime;

        return sortedAnime.filter((a) => {
            const romaji = (a.title?.romaji ?? '').toLowerCase();
            const english = (a.title?.english ?? '').toLowerCase();
            return romaji.includes(query) || english.includes(query);
        });
    }, [sortedAnime, searchTerm]);

    const navigate = useNavigate();
    const handleOpenDetails = (a) => {
        navigate(`/admin/anime/${a.anime_id}`, {
            state: { anime: a }
        });
    };

    if (loading) { return; }

    return (
        <div className={styles['container']}>
            <div className={styles['table-header']}>
                <h1 className={styles['page-title']}>Anime Management</h1>
                <p className={styles['table-caption']}>
                    Click &ldquo;Details&rdquo; on an anime to modify its row in the <code>anime</code> table.
                </p>
                <input
                    className='shared-text-input'
                    type="text"
                    id="anime_input"
                    data-testid="anime-input"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    placeholder="Search for an anime..."
                />
            </div>

            {filteredAnime.length > 0 ? (
                <div className={styles['table-wrapper']}>
                    <table className={styles['anime-table']}>
                        <thead>
                            <tr>
                                <th>ID</th>
                                <th>Title</th>
                                <th>Modify</th>
                            </tr>
                        </thead>
                        <tbody>
                            {filteredAnime.map((a) => {
                                return (
                                    <tr key={a.anime_id}>
                                        <td className={styles['id-cell']} data-label="ID" data-testid="id-td">{a.anime_id}</td>
                                        <td>{a.title.romaji || a.title.english}</td>
                                        <td className={styles['stats-link']} data-label="Details" data-testid="details-td">
                                            <span onClick={() => handleOpenDetails(a)}>Details</span>
                                        </td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                </div>
            ) : ( <p className={styles['table-caption']}>No anime found.</p>
            )}
        </div>
    )
}