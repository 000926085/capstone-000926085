import { useState, useEffect, useMemo } from 'react';
import { useLocation, useParams } from 'react-router-dom';
import { useUpdateAnime } from '../../hooks/useUpdateAnime';
import styles from './AdminAnimeDetails.module.css';
import { API_URL } from '../../constants/anime';

const getInitialFormData = (anime) => ({
    anilist_id: anime?.anilist_id ?? '',
    title: {
        romaji: anime?.title?.romaji ?? '',
        english: anime?.title?.english ?? '',
    },
    format: anime?.format ?? '',
    episodes: anime?.episodes ?? '',
    status: anime?.status ?? '',
    start_date: anime?.start_date ?? '',
    end_date: anime?.end_date ?? '',
    mean_score: anime?.mean_score ?? '',
    popularity: anime?.popularity ?? '',
    source: anime?.source ?? '',
    cover: anime?.cover ?? '',
});

export default function AdminAnimeDetails() {
    const { animeId } = useParams();
    const location = useLocation();
    const initialAnime = location.state?.anime;
    const {
        anime,
        formData,
        saving,
        statusMessage,
        errorMessage,
        handleChange,
        handleSubmit,
    } = useUpdateAnime(animeId, initialAnime);

    const [allGenres, setAllGenres] = useState([]);
    const [selectedGenreIds, setSelectedGenreIds] = useState([]);

    useEffect(() => {
        let active = true;

        async function loadGenres() {
            try {
                const res = await fetch(`${API_URL}/api/genres`);
                if (!res.ok) {
                    const text = await res.text();
                    throw new Error(`Request failed (${res.status}): ${text.slice(0, 120)}`);
                }
                const data = await res.json();
                if (active) {
                    setAllGenres(data);
                }
            } catch (err) {
                if (active) {
                    console.error('Failed to load genres:', err);
                }
            }
        }

        loadGenres();
        return () => { active = false; };
    }, []);

    useEffect(() => {
        if (!anime?.genres) return;

        const initialIds = anime.genres
            .map((g) => g?.genre_id ?? g?.genres?.genre_id)
            .filter((id) => id != null);

        setSelectedGenreIds(initialIds);
    }, [anime?.id]);

    const selectedSet = useMemo(
        () => new Set(selectedGenreIds),
        [selectedGenreIds]
    );

    const toggleGenre = (genreId) => {
        setSelectedGenreIds((prev) =>
            prev.includes(genreId)
                ? prev.filter((genre_id) => genre_id !== genreId)
                : [...prev, genreId]
        );
    };

    if (!anime) {
        return <p>No state passed for ID {animeId} — fetch by ID here.</p>;
    }

    return (
        <div className={styles['page-wrapper']}>
            <div className={styles['table-header']}>
                <h1 className={styles['page-title']}>Editing ID: {animeId}</h1>
                <p className={styles['table-caption']}>
                    To commit your changes, press Submit.
                </p>
            </div>

            <div className={styles['container']}>
                {formData.cover && (
                    <img src={formData.cover} alt={formData.title?.romaji || 'Cover'} />
                )}

                <form onSubmit={(e) => handleSubmit(e, selectedGenreIds)} className={styles['form-column']}>
                    <div className={styles['field-row']}>
                        <div className={styles['field-group']}>
                            <label htmlFor="english-title">English Title</label>
                            <input
                                id="english-title"
                                name="title.english"
                                type="text"
                                className="shared-text-input"
                                value={formData.title.english}
                                onChange={handleChange}
                            />
                        </div>

                        <div className={styles['field-group']}>
                            <label htmlFor="romaji-title">Romaji Title</label>
                            <input
                                id="romaji-title"
                                name="title.romaji"
                                type="text"
                                className="shared-text-input"
                                value={formData.title.romaji}
                                onChange={handleChange}
                            />
                        </div>
                    </div>

                    <div className={styles['field-row']}>
                        <div className={styles['field-group']}>
                            <label htmlFor="format">Format</label>
                            <input
                                id="format"
                                name="format"
                                type="text"
                                className="shared-text-input"
                                value={formData.format}
                                onChange={handleChange}
                            />
                        </div>

                        <div className={styles['field-group']}>
                            <label htmlFor="start_date">Started</label>
                            <input
                                id="start_date"
                                name="start_date"
                                type="date"
                                className="shared-text-input"
                                value={formData.start_date}
                                onChange={handleChange}
                            />
                        </div>

                        <div className={styles['field-group']}>
                            <label htmlFor="end_date">Ended</label>
                            <input
                                id="end_date"
                                name="end_date"
                                type="date"
                                className="shared-text-input"
                                value={formData.end_date}
                                onChange={handleChange}
                            />
                        </div>
                    </div>

                    <div className={styles['field-row']}>
                        <div className={styles['field-group']}>
                            <label htmlFor="mean_score">Mean Score</label>
                            <input
                                id="mean_score"
                                name="mean_score"
                                type="text"
                                className="shared-text-input"
                                value={formData.mean_score}
                                onChange={handleChange}
                            />
                        </div>

                        <div className={styles['field-group']}>
                            <label htmlFor="popularity">Popularity</label>
                            <input
                                id="popularity"
                                name="popularity"
                                type="text"
                                className="shared-text-input"
                                value={formData.popularity}
                                onChange={handleChange}
                            />
                        </div>
                    </div>

                    <div className={styles['field-row']}>
                        <div className={styles['field-group']}>
                            <label>Genres</label>
                            <div className={styles['genre-list']} role="group">
                                {allGenres.map((genre) => {
                                    const isSelected = selectedSet.has(genre.genre_id);
                                    return (
                                        <button
                                            key={genre.genre_id}
                                            type="button"
                                            aria-pressed={isSelected}
                                            onClick={() => toggleGenre(genre.genre_id)}
                                            className={`${styles['genre-btn']} ${
                                                isSelected ? styles['genre-btn--selected'] : ''
                                            }`}
                                            data-testid="genre-btn"
                                        >
                                            {genre.name}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    </div>

                    <div>
                        <button type="submit" disabled={saving}>
                            {saving ? 'Saving...' : 'Submit'}
                        </button>
                        {statusMessage && <span data-testid="status-msg">{statusMessage}</span>}
                        {errorMessage && <span role="alert">{errorMessage}</span>}
                    </div>
                </form>
            </div>
        </div>
    );
}