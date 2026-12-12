import { useState } from "react";
import styles from "./FilterBar.module.css";

const PAGE_SIZE_OPTIONS = [10, 25, 50, 100];

export default function FilterBar({
    selectedStatuses, 
    onStatusChange, 
    search, 
    onSearchChange, 
    itemsPerPage, 
    onItemsPerPageChange,
    formats,
    hiddenFormats = [],
    onFormatToggle,
    sources,
    hiddenSources = [],
    onSourceToggle}) {

    const [showAdvanced, setShowAdvanced] = useState(false);
    const hiddenCount = hiddenFormats.length + hiddenSources.length;

    const formatSourceString = (str) => {
        return str
            .toLowerCase()
            .replaceAll("_", " ")
            .replace(/\b\w/g, (char) => char.toUpperCase());
    };

    return (
        <div className={styles['filter-bar']}>
            {/* Items Per Page Radios */}
            <div className={styles['filter-group']}>
                <span className={styles['filter-title']}>Items Per Page:</span>
                {PAGE_SIZE_OPTIONS.map((option) => (
                    <label key={option} className={styles['filter-radio-label']}>
                        <input
                            type="radio"
                            name="itemsPerPage"
                            value={option}
                            checked={itemsPerPage === option}
                            onChange={onItemsPerPageChange}
                        />
                        {option}
                    </label>
                ))}
            </div>

            {/* Status Checkboxes */}
            <div className={styles['filter-group']}>
                <span className={styles['filter-title']}>List Status:</span>
                {selectedStatuses.map((s) => (
                    <label key={s.status} className={styles['filter-checkbox-label']}>
                        <input
                            type="checkbox"
                            checked={s.checked}
                            onChange={() => onStatusChange(s.status)}
                        />
                        {s.status}
                    </label>
                ))}
            </div>

            {/* Search Input */}
            <div className={styles['filter-group']}>
                <label className={styles['filter-title']}>
                    Search for an Anime: 
                    <input 
                        type="text" 
                        value={search} 
                        onChange={onSearchChange} 
                        data-testid="title-search-input"
                        placeholder="Type to filter..."
                    />
                </label>
            </div>

            <div className={styles['filter-group']}>
                <button
                    type="button"
                    className={styles['advanced-toggle']}
                    onClick={() => setShowAdvanced((prev) => !prev)}
                >
                    <span style={{fontWeight: 'bold'}}>Advanced Filters</span>
                    {hiddenCount > 0 && (
                        <span className={styles['filter-badge']}>
                            {hiddenCount} hidden
                        </span>
                    )}
                    <span className={styles['chevron']}>
                        {showAdvanced ? "▲" : "▼"}
                    </span>
                </button>
            </div>

            {showAdvanced && (
                <div className={styles['advanced-section']}>
                    <div className={styles['filter-group']}>
                        <span className={styles['filter-title']}>Format:</span>
                        {formats.length > 0
                        ? formats.map((format) => (
                            <label key={format} className={styles['filter-checkbox-label']}>
                                <input
                                    type="checkbox"
                                    checked={!hiddenFormats.includes(format)}
                                    onChange={() => onFormatToggle(format)}
                                />
                                {format}
                            </label>
                        ))
                        : <span className={styles['filter-title']}>No formats applicable.</span>}
                    </div>

                    <div className={styles['filter-group']}>
                        <span className={styles['filter-title']}>Sources:</span>
                        {sources.length > 0
                        ? sources.map((source) => (
                            <label key={source} className={styles['filter-checkbox-label']}>
                                <input
                                    type="checkbox"
                                    checked={!hiddenSources.includes(source)}
                                    onChange={() => onSourceToggle(source)}
                                />
                                {formatSourceString(source)}
                            </label>
                        ))
                        : <span className={styles['filter-title']}>No sources applicable.</span>}
                    </div>
                </div>
            )}
        </div>
    );
}