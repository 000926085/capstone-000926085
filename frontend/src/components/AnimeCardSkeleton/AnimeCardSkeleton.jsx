import React from 'react';
import styles from '../AnimeCard/AnimeCard.module.css';

export default function AnimeCardSkeleton() {
    return (
        <div className={styles['anime-card']} aria-hidden="true">
            <div className={`${styles['card-poster-wrapper']} ${styles.skeleton}`} />

            <div className={styles['card-content']}>
                <div className={styles['card-header']}>
                    <div className={`${styles.skeleton} ${styles['skeleton-badge']}`} />
                    <div className={`${styles.skeleton} ${styles['skeleton-points']}`} />
                </div>

                <div className={`${styles.skeleton} ${styles['skeleton-title']}`} />

                <div className={styles['attributes-container']}>
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                    <div className={`${styles.skeleton} ${styles['skeleton-chip']}`} />
                </div>

                <div className={styles['card-footer']}>
                    <div className={styles['stats-row']}>
                        <div className={`${styles.skeleton} ${styles['skeleton-stat']}`} />
                        <div className={`${styles.skeleton} ${styles['skeleton-stat']}`} />
                    </div>
                    <div className={`${styles.skeleton} ${styles['skeleton-btn']}`} />
                </div>
            </div>
        </div>
    );
}