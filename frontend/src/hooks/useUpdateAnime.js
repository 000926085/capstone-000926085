import { useState, useEffect } from 'react';
import { API_URL } from '../constants/anime';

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

const toNullableString = (val) => {
    if (val === '' || val === undefined || val === null) return null;
    const trimmed = String(val).trim();
    return trimmed === '' ? null : trimmed;
};

const toNullableInt = (val) => {
    if (val === '' || val === undefined || val === null) return null;
    const num = Number(val);
    return Number.isNaN(num) ? null : Math.trunc(num);
};

const buildUpdatePayload = (formData, genreIds) => {
    const payload = {
        anilist_id: toNullableInt(formData.anilist_id),
        title: {
            romaji: toNullableString(formData.title.romaji),
            english: toNullableString(formData.title.english),
        },
        format: toNullableString(formData.format),
        episodes: toNullableInt(formData.episodes),
        status: toNullableString(formData.status),
        start_date: toNullableString(formData.start_date),
        end_date: toNullableString(formData.end_date),
        mean_score: toNullableInt(formData.mean_score),
        popularity: toNullableInt(formData.popularity),
        source: toNullableString(formData.source),
        cover: toNullableString(formData.cover),
    };

    if (Array.isArray(genreIds)) {
        payload.genre_ids = genreIds;
    }

    return payload;
};

export function useUpdateAnime(animeId, initialAnime) {
    const [anime, setAnime] = useState(initialAnime);
    const [formData, setFormData] = useState(() => getInitialFormData(initialAnime));
    const [saving, setSaving] = useState(false);
    const [statusMessage, setStatusMessage] = useState(null);
    const [errorMessage, setErrorMessage] = useState(null);

    useEffect(() => {
        setAnime(initialAnime);
        if (initialAnime) {
            setFormData(getInitialFormData(initialAnime));
        }
    }, [initialAnime]);

    const handleChange = (e) => {
        const { name, value } = e.target;
        setStatusMessage(null);
        setErrorMessage(null);

        if (name.includes('.')) {
            const [parent, child] = name.split('.');
            setFormData((prev) => ({
                ...prev,
                [parent]: {
                    ...prev[parent],
                    [child]: value,
                },
            }));
            return;
        }

        setFormData((prev) => ({
            ...prev,
            [name]: value,
        }));
    };

    const handleSubmit = async (e, genreIds) => {
        if (e) e.preventDefault();
        setSaving(true);
        setStatusMessage(null);
        setErrorMessage(null);

        try {
            const payload = buildUpdatePayload(formData, genreIds);
            const response = await fetch(`${API_URL}/api/anime/${animeId}`, {
                method: 'PATCH',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(payload),
            });

            const data = await response.json().catch(() => null);

            if (!response.ok) {
                throw new Error(data?.detail || `Failed to update anime (${response.status})`);
            }

            setAnime(data);
            setFormData(getInitialFormData(data));
            setStatusMessage('Changes saved.');
            return data;
        } catch (err) {
            setErrorMessage(err.message || 'Something went wrong while saving.');
            return null;
        } finally {
            setSaving(false);
        }
    };

    return {
        anime,
        formData,
        saving,
        statusMessage,
        errorMessage,
        handleChange,
        handleSubmit,
    };
}