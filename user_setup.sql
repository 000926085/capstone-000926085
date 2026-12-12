-- Stored procedure that lives on Supabase.
-- Used when importing or updating a user.
CREATE OR REPLACE FUNCTION user_setup (
  p_anime JSONB,
  p_username TEXT,
  p_avatar TEXT,
  p_genres_affinity JSONB DEFAULT '[]'::jsonb,
  p_tags_affinity JSONB DEFAULT '[]'::jsonb,
  p_studios_affinity JSONB DEFAULT '[]'::jsonb,
  p_directors_affinity JSONB DEFAULT '[]'::jsonb,
  p_update_timestamp BOOLEAN DEFAULT TRUE
)
RETURNS void
LANGUAGE plpgsql
AS $$
DECLARE
  v_user_id BIGINT;
BEGIN
  -- Insert/update the user.
  INSERT INTO public.users (username, pfp, last_updated)
  VALUES (
    p_username,
    p_avatar,
    CASE
      WHEN p_update_timestamp THEN CURRENT_TIMESTAMP
      ELSE 'epoch'::timestamptz
    END
  )
  ON CONFLICT (username)
  DO UPDATE SET
    pfp = EXCLUDED.pfp,
    last_updated = CASE
      WHEN p_update_timestamp THEN EXCLUDED.last_updated
      ELSE public.users.last_updated
    END
  RETURNING user_id INTO v_user_id;

  -- Temporary table for mapping AniList IDs to database IDs.
  CREATE TEMP TABLE temp_anime (
    anime_id BIGINT NOT NULL,
    anilist_id INTEGER PRIMARY KEY
  ) ON COMMIT DROP;

  -- Insert or update anime only when its data has changed.
  WITH upserted_anime AS (
    INSERT INTO public.anime (
      anilist_id,
      title,
      format,
      episodes,
      status,
      start_date,
      end_date,
      mean_score,
      popularity,
      source,
      cover
    )
    SELECT
      (elem->>'anilist_id')::INT,
      elem->'title',
      elem->>'format',
      (elem->>'episodes')::INT,
      elem->>'status',
      NULLIF(elem->>'startDate', '')::DATE,
      NULLIF(elem->>'endDate', '')::DATE,
      (elem->>'meanScore')::INT,
      (elem->>'popularity')::INT,
      elem->>'source',
      elem->>'cover'
    FROM jsonb_array_elements(p_anime) AS elem
    ON CONFLICT (anilist_id)
    DO UPDATE SET
      title = EXCLUDED.title,
      format = EXCLUDED.format,
      episodes = EXCLUDED.episodes,
      status = EXCLUDED.status,
      start_date = EXCLUDED.start_date,
      end_date = EXCLUDED.end_date,
      mean_score = EXCLUDED.mean_score,
      popularity = EXCLUDED.popularity,
      source = EXCLUDED.source,
      cover = EXCLUDED.cover
    WHERE (
      public.anime.title,
      public.anime.format,
      public.anime.episodes,
      public.anime.status,
      public.anime.start_date,
      public.anime.end_date,
      public.anime.mean_score,
      public.anime.popularity,
      public.anime.source,
      public.anime.cover
    ) IS DISTINCT FROM (
      EXCLUDED.title,
      EXCLUDED.format,
      EXCLUDED.episodes,
      EXCLUDED.status,
      EXCLUDED.start_date,
      EXCLUDED.end_date,
      EXCLUDED.mean_score,
      EXCLUDED.popularity,
      EXCLUDED.source,
      EXCLUDED.cover
    )
    RETURNING anime_id, anilist_id
  )
  INSERT INTO temp_anime (anime_id, anilist_id)
  SELECT anime_id, anilist_id
  FROM upserted_anime;

  -- The upsert above does not RETURNING unchanged rows.
  -- Fill in mappings for existing anime that did not need an update.
  INSERT INTO temp_anime (anime_id, anilist_id)
  SELECT a.anime_id, a.anilist_id
  FROM jsonb_array_elements(p_anime) AS elem
  JOIN public.anime a
    ON a.anilist_id = (elem->>'anilist_id')::INT
  WHERE NOT EXISTS (
    SELECT 1
    FROM temp_anime m
    WHERE m.anilist_id = a.anilist_id
  );

  -- Insert stub rows for anime appearing only as recommendations.
  INSERT INTO public.anime (
    anilist_id,
    title
  )
  SELECT DISTINCT
    (rec_elem.rec->'mediaRecommendation'->>'id')::INT,
    rec_elem.rec->'mediaRecommendation'->'title'
  FROM jsonb_array_elements(p_anime) AS elem
  CROSS JOIN LATERAL jsonb_array_elements(
    COALESCE(elem->'recommendations'->'nodes', '[]'::jsonb)
  ) WITH ORDINALITY AS rec_elem(rec, rank)
  WHERE rec_elem.rec->'mediaRecommendation'->>'id' IS NOT NULL
  ON CONFLICT (anilist_id) DO NOTHING;

  -- Insert/update AniList recommendations.
  INSERT INTO public.anilist_recommendations (
    anime_id,
    recommended_anime_id,
    rank
  )
  SELECT
    source.anime_id,
    recommended.anime_id,
    rec_elem.rank::INT
  FROM jsonb_array_elements(p_anime) AS elem
  JOIN temp_anime source
    ON (elem->>'anilist_id')::INT = source.anilist_id
  CROSS JOIN LATERAL jsonb_array_elements(
    COALESCE(elem->'recommendations'->'nodes', '[]'::jsonb)
  ) WITH ORDINALITY AS rec_elem(rec, rank)
  JOIN public.anime recommended
    ON recommended.anilist_id =
      (rec_elem.rec->'mediaRecommendation'->>'id')::INT
  WHERE rec_elem.rec->'mediaRecommendation'->>'id' IS NOT NULL
  ON CONFLICT (anime_id, recommended_anime_id)
  DO UPDATE SET
    rank = EXCLUDED.rank;

  -- Insert new genres.
  INSERT INTO public.genres (name)
  SELECT DISTINCT genre_name
  FROM jsonb_array_elements(p_anime) AS elem,
       jsonb_array_elements_text(elem->'genres') AS genre_name
  ON CONFLICT (name) DO NOTHING;

  -- Insert new tags.
  INSERT INTO public.tags (name)
  SELECT DISTINCT tag_elem->>'name'
  FROM jsonb_array_elements(p_anime) AS elem,
       jsonb_array_elements(elem->'tags') AS tag_elem
  ON CONFLICT (name) DO NOTHING;

  -- Insert new main studios.
  INSERT INTO public.studios (anilist_id, name)
  SELECT DISTINCT
    (studio_elem->'node'->>'id')::INT,
    studio_elem->'node'->>'name'
  FROM jsonb_array_elements(p_anime) AS elem,
       jsonb_array_elements(elem->'studios'->'edges') AS studio_elem
  WHERE studio_elem->'node'->>'name' IS NOT NULL
    AND (studio_elem->>'isMain')::BOOLEAN IS TRUE
  ON CONFLICT DO NOTHING;

  -- Insert new directors.
  INSERT INTO public.directors (anilist_id, name)
  SELECT
    MAX((staff_elem->'node'->>'id')::INT),
    CONCAT_WS(
      ' ',
      staff_elem->'node'->'name'->>'first',
      staff_elem->'node'->'name'->>'last'
    )
  FROM jsonb_array_elements(p_anime) AS elem
  CROSS JOIN LATERAL jsonb_array_elements(
    elem->'staff'->'edges'
  ) AS staff_elem
  WHERE staff_elem->>'role' = 'Director'
    AND staff_elem->'node'->>'name' IS NOT NULL
  GROUP BY CONCAT_WS(
    ' ',
    staff_elem->'node'->'name'->>'first',
    staff_elem->'node'->'name'->>'last'
  )
  ON CONFLICT (name) DO UPDATE SET
    anilist_id = EXCLUDED.anilist_id;

  -- Store anime/genre associations.
  INSERT INTO public.anime_genres (genre_id, anime_id)
  SELECT
    g.genre_id,
    m.anime_id
  FROM jsonb_array_elements(p_anime) AS elem
  JOIN temp_anime m
    ON (elem->>'anilist_id')::INT = m.anilist_id
  CROSS JOIN LATERAL jsonb_array_elements_text(
    elem->'genres'
  ) AS genre_name
  JOIN public.genres g
    ON g.name = genre_name
  ON CONFLICT (genre_id, anime_id) DO NOTHING;

  -- Store anime/tag associations; skip unchanged similarities.
  INSERT INTO public.anime_tags (tag_id, anime_id, similarity)
  SELECT
    t.tag_id,
    m.anime_id,
    COALESCE((tag_elem->>'rank')::INT, 0)
  FROM jsonb_array_elements(p_anime) AS elem
  JOIN temp_anime m
    ON (elem->>'anilist_id')::INT = m.anilist_id
  CROSS JOIN LATERAL jsonb_array_elements(
    elem->'tags'
  ) AS tag_elem
  JOIN public.tags t
    ON t.name = tag_elem->>'name'
  ON CONFLICT (tag_id, anime_id)
  DO UPDATE SET
    similarity = EXCLUDED.similarity
  WHERE public.anime_tags.similarity
    IS DISTINCT FROM EXCLUDED.similarity;

  -- Store anime/studio associations.
  INSERT INTO public.anime_studios (studio_id, anime_id)
  SELECT
    s.studio_id,
    m.anime_id
  FROM jsonb_array_elements(p_anime) AS elem
  JOIN temp_anime m
    ON (elem->>'anilist_id')::INT = m.anilist_id
  CROSS JOIN LATERAL jsonb_array_elements(
    elem->'studios'->'edges'
  ) AS studio_elem
  JOIN public.studios s
    ON s.name = studio_elem->'node'->>'name'
  WHERE (studio_elem->>'isMain')::BOOLEAN IS TRUE
  ON CONFLICT (studio_id, anime_id) DO NOTHING;

  -- Store anime/director associations.
  INSERT INTO public.anime_directors (director_id, anime_id)
  SELECT
    d.director_id,
    m.anime_id
  FROM jsonb_array_elements(p_anime) AS elem
  JOIN temp_anime m
    ON (elem->>'anilist_id')::INT = m.anilist_id
  CROSS JOIN LATERAL jsonb_array_elements(
    elem->'staff'->'edges'
  ) AS staff_elem
  JOIN public.directors d
    ON d.name = CONCAT_WS(
      ' ',
      staff_elem->'node'->'name'->>'first',
      staff_elem->'node'->'name'->>'last'
    )
  WHERE staff_elem->>'role' = 'Director'
  ON CONFLICT (director_id, anime_id) DO NOTHING;

  -- Sync the user's anime list, skipping unchanged rows.
  INSERT INTO public.users_anime (
    user_id,
    anime_id,
    list_status,
    score
  )
  SELECT
    v_user_id,
    m.anime_id,
    elem->>'user_status',
    (elem->>'user_score')::FLOAT
  FROM jsonb_array_elements(p_anime) AS elem
  JOIN temp_anime m
    ON (elem->>'anilist_id')::INT = m.anilist_id
  ON CONFLICT (user_id, anime_id)
  DO UPDATE SET
    list_status = EXCLUDED.list_status,
    score = EXCLUDED.score
  WHERE (
    public.users_anime.list_status,
    public.users_anime.score
  ) IS DISTINCT FROM (
    EXCLUDED.list_status,
    EXCLUDED.score
  );

  -- Store user genre affinities; skip unchanged values.
  IF jsonb_array_length(p_genres_affinity) > 0 THEN
    INSERT INTO public.user_genres_affinity (
      user_id,
      genre_id,
      affinity
    )
    SELECT
      v_user_id,
      g.genre_id,
      elem->'affinity'
    FROM jsonb_array_elements(p_genres_affinity) AS elem
    JOIN public.genres g
      ON g.name = elem->>'genre'
    ON CONFLICT (user_id, genre_id)
    DO UPDATE SET
      affinity = EXCLUDED.affinity
    WHERE public.user_genres_affinity.affinity
      IS DISTINCT FROM EXCLUDED.affinity;
  END IF;

  -- Store user tag affinities; skip unchanged values.
  IF jsonb_array_length(p_tags_affinity) > 0 THEN
    INSERT INTO public.user_tags_affinity (
      user_id,
      tag_id,
      affinity
    )
    SELECT
      v_user_id,
      t.tag_id,
      elem->'affinity'
    FROM jsonb_array_elements(p_tags_affinity) AS elem
    JOIN public.tags t
      ON t.name = elem->>'tag'
    ON CONFLICT (user_id, tag_id)
    DO UPDATE SET
      affinity = EXCLUDED.affinity
    WHERE public.user_tags_affinity.affinity
      IS DISTINCT FROM EXCLUDED.affinity;
  END IF;

  -- Store user studio affinities; skip unchanged values.
  IF jsonb_array_length(p_studios_affinity) > 0 THEN
    INSERT INTO public.user_studios_affinity (
      user_id,
      studio_id,
      affinity
    )
    SELECT
      v_user_id,
      s.studio_id,
      elem->'affinity'
    FROM jsonb_array_elements(p_studios_affinity) AS elem
    JOIN public.studios s
      ON s.name = elem->>'studio'
    ON CONFLICT (user_id, studio_id)
    DO UPDATE SET
      affinity = EXCLUDED.affinity
    WHERE public.user_studios_affinity.affinity
      IS DISTINCT FROM EXCLUDED.affinity;
  END IF;

  -- Store user director affinities; skip unchanged values.
  IF jsonb_array_length(p_directors_affinity) > 0 THEN
    INSERT INTO public.user_directors_affinity (
      user_id,
      director_id,
      affinity
    )
    SELECT
      v_user_id,
      d.director_id,
      elem->'affinity'
    FROM jsonb_array_elements(p_directors_affinity) AS elem
    JOIN public.directors d
      ON d.name = elem->>'director'
    ON CONFLICT (user_id, director_id)
    DO UPDATE SET
      affinity = EXCLUDED.affinity
    WHERE public.user_directors_affinity.affinity
      IS DISTINCT FROM EXCLUDED.affinity;
  END IF;

END;
$$;