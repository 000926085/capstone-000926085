import { useState, useEffect, useMemo } from 'react';
import { useNavigate } from 'react-router-dom'
import { useFetchAllAnime } from '../../hooks/useFetchAllAnime';

import styles from './AdminAnimeManagement.module.css';

export default function AdminAnimeManagement() {
    const { anime, loading, error } = useFetchAllAnime();
    const sortedAnime = [...(anime || [])].sort((a, b) => {
        const titleA = a.title?.romaji || a.title?.english || '';
        const titleB = b.title?.romaji || b.title?.english || '';
        return titleA.localeCompare(titleB);
    });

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
            </div>

            {sortedAnime.length > 0 ? (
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
                            {sortedAnime.map((a) => {
                                return (
                                    <tr key={a.anime_id}>
                                        <td className={styles['id-cell']} data-label="ID">{a.anime_id}</td>
                                        <td>{a.title.romaji || a.title.english}</td>
                                        <td className={styles['stats-link']} data-label="Details">
                                            <span onClick={() => handleOpenDetails(a)}>Details</span>
                                        </td>
                                    </tr>
                                )
                            })}
                        </tbody>
                    </table>
                </div>
            ) : ( <p>No anime found.</p>
            )}
        </div>
    )
}