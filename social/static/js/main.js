// CSRF Token helper
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Toggle Like
async function toggleLike(postId) {
    const response = await fetch(`/post/${postId}/like/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': getCookie('csrftoken') }
    });
    const data = await response.json();

    const btn = document.querySelector(`#post-${postId} .like-btn`);
    const count = document.getElementById(`like-count-${postId}`);
    count.textContent = data.count;

    if (data.liked) {
        btn.classList.add('liked');
        btn.textContent = '❤️ Like';
    } else {
        btn.classList.remove('liked');
        btn.textContent = '🤍 Like';
    }
}

// Toggle Comments
function toggleComments(postId) {
    const section = document.getElementById(`comments-${postId}`);
    section.style.display = section.style.display === 'none' ? 'block' : 'none';
}

// Add Comment
async function addComment(postId) {
    const input = document.getElementById(`comment-input-${postId}`);
    const content = input.value.trim();
    if (!content) return;

    const response = await fetch(`/post/${postId}/comment/`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ content })
    });

    const data = await response.json();
    if (data.id) {
        const section = document.getElementById(`comments-${postId}`);
        const addCommentDiv = section.querySelector('.add-comment');
        const commentEl = document.createElement('div');
        commentEl.className = 'comment';
        commentEl.innerHTML = `
            <a href="/profile/${data.author}/" class="comment-author">${data.author}</a>
            <span class="comment-text">${data.content}</span>
        `;
        section.insertBefore(commentEl, addCommentDiv);
        input.value = '';
    }
}

// Toggle Follow
async function toggleFollow(username) {
    const response = await fetch(`/profile/${username}/follow/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': getCookie('csrftoken') }
    });
    const data = await response.json();

    const btn = document.getElementById('follow-btn');
    const countEl = document.getElementById('followers-count');

    if (data.following) {
        btn.textContent = '✅ Following';
        btn.classList.add('following');
    } else {
        btn.textContent = '➕ Follow';
        btn.classList.remove('following');
    }
    if (countEl) countEl.textContent = data.followers_count;
}
