import { useState, useEffect } from 'react';
import ReactPaginateModule from 'react-paginate';
const ReactPaginate = ReactPaginateModule.default || ReactPaginateModule;

import styles from './Pagination.module.css';

export default function Pagination({ pageCount, currentPage, onPageChange }) {
    const [range, setRange] = useState(5);

    useEffect(() => {
        const handleResize = () => {
            const w = window.innerWidth;
            setRange(w < 600 ? 1 : 5);
        };

        handleResize();
        window.addEventListener('resize', handleResize);
        return () => window.removeEventListener('resize', handleResize);
    }, []);

    if (pageCount <= 1) return null;

    return (
        <ReactPaginate
            breakLabel="..."
            nextLabel=">"
            onPageChange={onPageChange}
            pageRangeDisplayed={range}
            marginPagesDisplayed={1}  
            pageCount={pageCount}
            previousLabel="<"
            renderOnZeroPageCount={null}
            forcePage={currentPage}
            containerClassName={styles['pagination']}
            activeClassName={styles['active']}
            pageClassName={styles['page-item']}
            pageLinkClassName={styles['page-link']}
            previousClassName={`${styles['page-item']} ${currentPage === 0 ? styles['disabled'] : ''}`}
            previousLinkClassName={styles['page-link']}
            nextClassName={`${styles['page-item']} ${currentPage === pageCount - 1 ? styles['disabled'] : ''}`}
            nextLinkClassName={styles['page-link']}
            breakClassName={styles['page-item']}
            breakLinkClassName={styles['page-link']}
            disabledClassName={styles['disabled']}
            disabledLinkClassName={styles['disabled-link']}
        />
    );
}