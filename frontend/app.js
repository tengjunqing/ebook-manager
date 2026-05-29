const API_BASE = '';

const app = Vue.createApp({
    data() {
        return {
            currentView: 'books',
            books: [],
            searchKeyword: '',
            isDragging: false,
            uploadProgress: 0,
            uploadMessage: '',
            uploadSuccess: false,
            showDetail: false,
            selectedBook: {},
            showDeleteConfirm: false,
            bookToDelete: {},
            tags: [],
            newTagName: '',
            addTagInput: '',
            showReader: false,
            readerBook: null,
            readerProgress: 0,
            metaSearchTitle: '',
            metaSearchAuthor: '',
            metaSearchIsbn: '',
            metaResults: [],
            toastMessage: '',
            toastType: 'info',
            epubInstance: null,
            saveProgressTimer: null,
            currentPdfPage: 1,
            totalPdfPages: 0,
        };
    },
    mounted() {
        this.loadBooks();
        window.addEventListener('beforeunload', () => {
            this.saveCurrentProgress();
        });
    },
    methods: {
        async loadBooks() {
            try {
                const resp = await axios.get(`${API_BASE}/books/`);
                this.books = resp.data;
            } catch (e) {
                this.showToast('加载书籍失败', 'error');
            }
        },
        async searchBooks() {
            if (!this.searchKeyword.trim()) {
                this.loadBooks();
                return;
            }
            try {
                const resp = await axios.get(`${API_BASE}/books/`, {
                    params: { keyword: this.searchKeyword }
                });
                this.books = resp.data;
            } catch (e) {
                this.showToast('搜索失败', 'error');
            }
        },
        async handleFileSelect(e) {
            const file = e.target.files[0];
            if (file) this.uploadFile(file);
        },
        handleDrop(e) {
            this.isDragging = false;
            const file = e.dataTransfer.files[0];
            if (file) this.uploadFile(file);
        },
        async uploadFile(file) {
            const formData = new FormData();
            formData.append('file', file);
            this.uploadProgress = 0;
            this.uploadMessage = '';
            try {
                const resp = await axios.post(`${API_BASE}/books/upload`, formData, {
                    headers: { 'Content-Type': 'multipart/form-data' },
                    onUploadProgress: (e) => {
                        this.uploadProgress = Math.round((e.loaded / e.total) * 100);
                    }
                });
                this.uploadSuccess = true;
                this.uploadMessage = `《${resp.data.title}》上传成功！`;
                this.loadBooks();
            } catch (e) {
                this.uploadSuccess = false;
                this.uploadMessage = e.response?.data?.detail || '上传失败';
            }
        },
        openBookDetail(book) {
            this.selectedBook = { ...book };
            this.addTagInput = '';
            this.metaSearchTitle = book.title;
            this.metaSearchAuthor = book.author;
            this.metaSearchIsbn = book.isbn;
            this.metaResults = [];
            this.showDetail = true;
        },
        async downloadBook(book) {
            window.open(`${API_BASE}/books/${book.id}/download`, '_blank');
        },
        confirmDelete(book) {
            this.bookToDelete = book;
            this.showDeleteConfirm = true;
        },
        async doDelete() {
            try {
                await axios.delete(`${API_BASE}/books/${this.bookToDelete.id}`);
                this.showDeleteConfirm = false;
                this.showDetail = false;
                this.showToast('删除成功', 'success');
                this.loadBooks();
            } catch (e) {
                this.showToast('删除失败', 'error');
            }
        },
        async addTagToBook(book) {
            if (!this.addTagInput.trim()) return;
            try {
                const resp = await axios.post(
                    `${API_BASE}/books/${book.id}/tags`,
                    null,
                    { params: { tag_name: this.addTagInput.trim() } }
                );
                this.selectedBook = resp.data;
                this.addTagInput = '';
                this.showToast('标签已添加', 'success');
            } catch (e) {
                this.showToast('添加标签失败', 'error');
            }
        },
        async removeTagFromBook(book, tag) {
            try {
                const resp = await axios.delete(
                    `${API_BASE}/books/${book.id}/tags/${tag.name}`
                );
                this.selectedBook = resp.data;
                this.showToast('标签已移除', 'success');
            } catch (e) {
                this.showToast('移除标签失败', 'error');
            }
        },
        async loadTags() {
            try {
                const resp = await axios.get(`${API_BASE}/books/tags/list`);
                this.tags = resp.data;
            } catch (e) {
                this.showToast('加载标签失败', 'error');
            }
        },
        async createTag() {
            if (!this.newTagName.trim()) return;
            this.showToast('请通过书籍详情添加标签', 'info');
        },
        async searchOnlineMetadata() {
            try {
                const resp = await axios.get(`${API_BASE}/books/search/metadata`, {
                    params: {
                        title: this.metaSearchTitle,
                        author: this.metaSearchAuthor,
                        isbn: this.metaSearchIsbn,
                    }
                });
                this.metaResults = resp.data;
                if (!this.metaResults.length) {
                    this.showToast('未找到相关元数据', 'info');
                }
            } catch (e) {
                this.showToast('搜索元数据失败', 'error');
            }
        },
        async applyMetadata(book, result) {
            try {
                const resp = await axios.post(
                    `${API_BASE}/books/metadata/${result.source_name}/${result.source_id}`,
                    null,
                    { params: { book_id: book.id } }
                );
                this.selectedBook = resp.data;
                this.metaResults = [];
                this.showToast('元数据已更新', 'success');
                this.loadBooks();
            } catch (e) {
                this.showToast('应用元数据失败', 'error');
            }
        },
        async loadReadingProgress(bookId) {
            try {
                const resp = await axios.get(`${API_BASE}/reading/progress/${bookId}`);
                return resp.data;
            } catch (e) {
                return null;
            }
        },
        async saveCurrentProgress() {
            if (!this.readerBook) return;
            let position = 0;
            let total = 0;

            if (this.readerBook.file_format === 'epub' && this.epubInstance) {
                try {
                    const location = this.epubInstance.rendition.currentLocation();
                    if (location && location.start) {
                        position = location.start.index || 0;
                    }
                    total = this.epubInstance.locations.length || 0;
                } catch (e) { /* ignore */ }
            } else if (this.readerBook.file_format === 'pdf') {
                position = this.currentPdfPage;
                total = this.totalPdfPages;
            }

            if (this.readerProgress > 0) {
                try {
                    await axios.post(`${API_BASE}/reading/progress`, {
                        book_id: this.readerBook.id,
                        current_position: position,
                        total_positions: total,
                        percentage: this.readerProgress / 100,
                    });
                } catch (e) { /* ignore */ }
            }
        },
        startProgressAutoSave() {
            if (this.saveProgressTimer) clearInterval(this.saveProgressTimer);
            this.saveProgressTimer = setInterval(() => {
                this.saveCurrentProgress();
            }, 10000);
        },
        stopProgressAutoSave() {
            if (this.saveProgressTimer) {
                clearInterval(this.saveProgressTimer);
                this.saveProgressTimer = null;
            }
        },
        async openReader(book) {
            this.readerBook = book;
            this.showDetail = false;
            this.showReader = true;
            this.readerProgress = 0;
            this.currentPdfPage = 1;
            this.totalPdfPages = 0;

            const saved = await this.loadReadingProgress(book.id);
            this.$nextTick(() => {
                this.initReader(book, saved);
            });
        },
        async initReader(book, savedProgress) {
            const container = document.getElementById('reader-container');
            container.innerHTML = '';

            if (book.file_format === 'epub') {
                this.initEpubReader(book, container, savedProgress);
            } else if (book.file_format === 'pdf') {
                this.initPdfReader(book, container, savedProgress);
            } else if (book.file_format === 'txt') {
                this.initTxtReader(book, container);
            } else {
                container.innerHTML = '<p style="text-align:center;padding:40px;color:#999;">暂不支持此格式的在线阅读，请下载后阅读</p>';
            }

            this.startProgressAutoSave();
        },
        initEpubReader(book, container, savedProgress) {
            const url = `${API_BASE}/books/${book.id}/download`;
            if (typeof ePub !== 'undefined') {
                try {
                    this.epubInstance = ePub(url);
                    const rendition = this.epubInstance.renderTo(container, {
                        width: '100%',
                        height: '100%',
                        spread: 'none',
                    });

                    this.epubInstance.locations.generate(1024).then(() => {
                        if (savedProgress && savedProgress.current_position > 0) {
                            this.readerProgress = Math.round(savedProgress.percentage * 100);
                            const cfi = this.epubInstance.locations.cfiFromPercentage(savedProgress.percentage);
                            rendition.display(cfi);
                        } else {
                            rendition.display();
                        }

                        this.epubInstance.on('relocated', (location) => {
                            const pct = this.epubInstance.locations.percentageFromCfi(location.start.cfi);
                            this.readerProgress = Math.round(pct * 100);
                        });
                    });

                    container.addEventListener('keydown', (e) => {
                        if (e.key === 'ArrowRight') rendition.next();
                        if (e.key === 'ArrowLeft') rendition.prev();
                    });
                } catch (err) {
                    container.innerHTML = `<p style="text-align:center;padding:40px;color:#e74c3c;">EPUB 阅读器加载失败: ${err.message}</p>`;
                }
            } else {
                container.innerHTML = '<p style="text-align:center;padding:40px;color:#999;">EPUB.js 未加载，请下载后阅读</p>';
            }
        },
        initPdfReader(book, container, savedProgress) {
            if (typeof pdfjsLib !== 'undefined') {
                const url = `${API_BASE}/books/${book.id}/download`;
                pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';

                let currentPage = 1;
                let totalPages = 0;
                const canvasContainer = document.createElement('div');
                canvasContainer.id = 'pdf-canvas-container';
                canvasContainer.style.cssText = 'overflow:auto;padding:20px;';
                container.appendChild(canvasContainer);

                const loadingTask = pdfjsLib.getDocument(url);
                loadingTask.promise.then((pdf) => {
                    totalPages = pdf.numPages;
                    this.totalPdfPages = totalPages;

                    if (savedProgress && savedProgress.current_position > 0) {
                        currentPage = Math.max(1, Math.min(savedProgress.current_position, totalPages));
                        this.readerProgress = Math.round((currentPage / totalPages) * 100);
                    }

                    this.currentPdfPage = currentPage;
                    this.renderPdfPage(pdf, currentPage, canvasContainer);

                    container.addEventListener('keydown', (e) => {
                        if (e.key === 'ArrowRight' && currentPage < totalPages) {
                            currentPage++;
                            this.currentPdfPage = currentPage;
                            this.renderPdfPage(pdf, currentPage, canvasContainer);
                            this.readerProgress = Math.round((currentPage / totalPages) * 100);
                        } else if (e.key === 'ArrowLeft' && currentPage > 1) {
                            currentPage--;
                            this.currentPdfPage = currentPage;
                            this.renderPdfPage(pdf, currentPage, canvasContainer);
                            this.readerProgress = Math.round((currentPage / totalPages) * 100);
                        }
                    });

                    const navDiv = document.createElement('div');
                    navDiv.style.cssText = 'text-align:center;padding:10px;position:sticky;top:0;background:white;z-index:10;border-bottom:1px solid #eee;';
                    navDiv.innerHTML = `
                        <button id="pdf-prev">上一页</button>
                        <span id="pdf-page-info" style="margin:0 12px;">${currentPage} / ${totalPages}</span>
                        <button id="pdf-next">下一页</button>
                    `;
                    container.insertBefore(navDiv, canvasContainer);

                    document.getElementById('pdf-prev').onclick = () => {
                        if (currentPage > 1) {
                            currentPage--;
                            this.currentPdfPage = currentPage;
                            this.renderPdfPage(pdf, currentPage, canvasContainer);
                            this.readerProgress = Math.round((currentPage / totalPages) * 100);
                            document.getElementById('pdf-page-info').textContent = `${currentPage} / ${totalPages}`;
                        }
                    };
                    document.getElementById('pdf-next').onclick = () => {
                        if (currentPage < totalPages) {
                            currentPage++;
                            this.currentPdfPage = currentPage;
                            this.renderPdfPage(pdf, currentPage, canvasContainer);
                            this.readerProgress = Math.round((currentPage / totalPages) * 100);
                            document.getElementById('pdf-page-info').textContent = `${currentPage} / ${totalPages}`;
                        }
                    };
                }).catch((err) => {
                    container.innerHTML = `<p style="text-align:center;padding:40px;color:#e74c3c;">PDF 加载失败: ${err.message}</p>`;
                });
            } else {
                container.innerHTML = '<p style="text-align:center;padding:40px;color:#999;">PDF.js 未加载，请下载后阅读</p>';
            }
        },
        renderPdfPage(pdf, pageNum, container) {
            pdf.getPage(pageNum).then((page) => {
                const containerWidth = container.clientWidth || 600;
                const scale = (containerWidth - 40) / page.getViewport({ scale: 1 }).width;
                const viewport = page.getViewport({ scale: Math.max(0.5, Math.min(scale, 2.5)) });
                container.innerHTML = '';
                const canvas = document.createElement('canvas');
                container.appendChild(canvas);
                const ctx = canvas.getContext('2d');
                canvas.height = viewport.height;
                canvas.width = viewport.width;
                page.render({ canvasContext: ctx, viewport });
            });
        },
        initTxtReader(book, container) {
            const url = `${API_BASE}/books/${book.id}/download`;
            fetch(url)
                .then((r) => r.text())
                .then((text) => {
                    const pre = document.createElement('pre');
                    pre.style.cssText = 'padding:24px;font-size:14px;line-height:1.8;white-space:pre-wrap;word-wrap:break-word;max-width:800px;margin:0 auto;';
                    pre.textContent = text;
                    container.appendChild(pre);
                    this.readerProgress = 100;
                })
                .catch(() => {
                    container.innerHTML = '<p style="text-align:center;padding:40px;color:#e74c3c;">TXT 文件加载失败</p>';
                });
        },
        async closeReader() {
            await this.saveCurrentProgress();
            this.stopProgressAutoSave();
            if (this.epubInstance) {
                this.epubInstance.destroy();
                this.epubInstance = null;
            }
            this.showReader = false;
            this.readerBook = null;
            this.readerProgress = 0;
        },
        formatSize(bytes) {
            if (!bytes) return '';
            if (bytes < 1024) return bytes + ' B';
            if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
            return (bytes / 1048576).toFixed(1) + ' MB';
        },
        showToast(msg, type = 'info') {
            this.toastMessage = msg;
            this.toastType = type;
            setTimeout(() => { this.toastMessage = ''; }, 3000);
        },
    },
});

app.mount('#app');