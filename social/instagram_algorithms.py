"""
Complete Instagram Algorithm Suite
All major algorithms used by Instagram for feed ranking, recommendations, and content discovery
"""

from django.utils import timezone
from django.db.models import Q, Count, F, Value, FloatField, DecimalField, Avg, Max
from django.db.models.functions import TruncDate
from datetime import timedelta
import math
from .models import Post, Profile
from django.contrib.auth.models import User
import numpy as np
from scipy.spatial.distance import cosine


class InstagramMainFeedAlgorithm:
    """
    Instagram's Primary Feed Ranking Algorithm
    Based on: saves, shares, comments, likes, time spent, and relationships
    
    This is Instagram's core algorithm used in the main feed
    """

    # Engagement weight multipliers (Instagram's estimated formula)
    ENGAGEMENT_MULTIPLIERS = {
        'save': 3.5,      # Highest priority - indicates user wants to revisit
        'share': 3.0,     # High priority - user spreading content
        'comment': 2.5,   # Medium-high - active engagement
        'like': 1.0,      # Base engagement
        'tag': 2.0,       # Tagged content
    }

    # Relationship multipliers
    RELATIONSHIP_MULTIPLIERS = {
        'close_friend': 1.80,
        'mutual_follower': 1.60,
        'frequent_interactor': 1.50,
        'following': 1.40,
        'follower': 0.90,
        'none': 0.50,
    }

    # Time-based decay
    DECAY_COEFFICIENTS = {
        'hours': 0.15,
        'days': 0.10,
    }

    @staticmethod
    def calculate_engagement_score(post):
        """
        Calculate weighted engagement score
        Instagram prioritizes: saves > shares > comments > likes
        """
        saves_count = getattr(post, 'metadata', None).saves_count if hasattr(post, 'metadata') else 0
        shares_count = getattr(post, 'metadata', None).shares_count if hasattr(post, 'metadata') else 0
        comments_count = post.comments.count()
        likes_count = post.likes.count()
        tags_count = post.content.count('@') if hasattr(post, 'content') else 0

        engagement_score = (
            (saves_count * InstagramMainFeedAlgorithm.ENGAGEMENT_MULTIPLIERS['save']) +
            (shares_count * InstagramMainFeedAlgorithm.ENGAGEMENT_MULTIPLIERS['share']) +
            (comments_count * InstagramMainFeedAlgorithm.ENGAGEMENT_MULTIPLIERS['comment']) +
            (likes_count * InstagramMainFeedAlgorithm.ENGAGEMENT_MULTIPLIERS['like']) +
            (tags_count * InstagramMainFeedAlgorithm.ENGAGEMENT_MULTIPLIERS['tag'])
        )

        return engagement_score

    @staticmethod
    def calculate_relationship_score(user, post_author):
        """
        Calculate relationship-based multiplier
        Instagram gives priority to content from accounts user frequently interacts with
        """
        user_profile = user.profile
        author_profile = post_author.profile

        # Check if close friend (Instagram's Close Friends feature)
        is_close_friend = user_profile.close_friends.filter(
            user=post_author
        ).exists() if hasattr(user_profile, 'close_friends') else False

        if is_close_friend:
            return InstagramMainFeedAlgorithm.RELATIONSHIP_MULTIPLIERS['close_friend']

        # Check mutual follower relationship
        is_following = user_profile.following.filter(user=post_author).exists()
        is_follower = author_profile.following.filter(user=user).exists()

        if is_following and is_follower:
            return InstagramMainFeedAlgorithm.RELATIONSHIP_MULTIPLIERS['mutual_follower']

        # Check if frequent interactor (user likes/comments on their posts frequently)
        from .extended_models import UserEngagement
        recent_interactions = UserEngagement.objects.filter(
            user=user,
            post__author=post_author,
            created_at__gte=timezone.now() - timedelta(days=30)
        ).count()

        if recent_interactions > 5:
            return InstagramMainFeedAlgorithm.RELATIONSHIP_MULTIPLIERS['frequent_interactor']

        if is_following:
            return InstagramMainFeedAlgorithm.RELATIONSHIP_MULTIPLIERS['following']

        if is_follower:
            return InstagramMainFeedAlgorithm.RELATIONSHIP_MULTIPLIERS['follower']

        return InstagramMainFeedAlgorithm.RELATIONSHIP_MULTIPLIERS['none']

    @staticmethod
    def calculate_recency_score(post):
        """
        Calculate time decay score
        Newer posts ranked higher, but decay is moderate to allow popular posts to surface
        """
        now = timezone.now()
        post_age_hours = (now - post.created_at).total_seconds() / 3600

        if post_age_hours < 1:
            recency_score = 1.0  # Full score for posts < 1 hour
        elif post_age_hours < 24:
            recency_score = math.exp(
                -InstagramMainFeedAlgorithm.DECAY_COEFFICIENTS['hours'] * post_age_hours
            )
        else:
            post_age_days = post_age_hours / 24
            recency_score = math.exp(
                -InstagramMainFeedAlgorithm.DECAY_COEFFICIENTS['days'] * post_age_days
            )

        return recency_score

    @staticmethod
    def calculate_time_spent(post, user):
        """
        Calculate time user typically spends on similar posts
        Higher time spent = more relevant to user
        """
        from .extended_models import UserEngagement
        
        # Get user's average view time for similar content
        similar_engagement = UserEngagement.objects.filter(
            user=user,
            engagement_type='view',
            post__author__profile__following__user=user  # From followed accounts
        )

        if similar_engagement.exists():
            avg_duration = similar_engagement.aggregate(
                Avg('duration_seconds')
            )['duration_seconds__avg'] or 0
            time_spent_score = min(avg_duration / 10, 2.0)  # Normalize to 0-2
        else:
            time_spent_score = 1.0

        return time_spent_score

    @staticmethod
    def calculate_final_score(post, user):
        """
        Instagram's Final Ranking Formula:
        Score = (Engagement × Relationship × Time_Spent) × Recency
        
        Approximate weights:
        - Engagement: 35%
        - Relationship: 30%
        - Time Spent: 20%
        - Recency: 15%
        """
        engagement_score = InstagramMainFeedAlgorithm.calculate_engagement_score(post)
        relationship_score = InstagramMainFeedAlgorithm.calculate_relationship_score(user, post.author)
        time_spent_score = InstagramMainFeedAlgorithm.calculate_time_spent(post, user)
        recency_score = InstagramMainFeedAlgorithm.calculate_recency_score(post)

        # Normalize engagement score
        engagement_normalized = min(engagement_score / 100, 5.0)

        final_score = (
            (engagement_normalized * 0.35) +
            (relationship_score * 0.30) +
            (time_spent_score * 0.20) +
            (recency_score * 0.15)
        )

        return final_score

    @staticmethod
    def get_feed(user, limit=20, offset=0):
        """Get Instagram-style main feed"""
        following_users = user.profile.following.values_list('user', flat=True)

        posts = Post.objects.filter(
            Q(author__in=following_users) | Q(author=user)
        ).select_related(
            'author', 'author__profile'
        ).prefetch_related(
            'likes', 'comments'
        ).distinct()

        # Score and rank
        scored_posts = [
            (post, InstagramMainFeedAlgorithm.calculate_final_score(post, user))
            for post in posts
        ]

        scored_posts.sort(key=lambda x: x[1], reverse=True)
        ranked_posts = [post for post, _ in scored_posts]

        return ranked_posts[offset:offset + limit], len(ranked_posts)


class InstagramExplorePageAlgorithm:
    """
    Instagram Explore Page Algorithm
    Recommends content from accounts user doesn't follow based on interests
    """

    @staticmethod
    def extract_user_interests(user):
        """
        Extract user interests from their engagement history
        """
        from .extended_models import UserEngagement
        
        # Get most liked/saved/engaged posts
        liked_posts = UserEngagement.objects.filter(
            user=user,
            engagement_type__in=['like', 'save', 'comment']
        ).values_list('post__id', flat=True)[:100]

        # Analyze content of liked posts
        liked_post_objects = Post.objects.filter(id__in=liked_posts)

        # Extract keywords from content (hashtags, mentions)
        interests = {
            'hashtags': [],
            'authors': [],
            'content_types': []
        }

        for post in liked_post_objects:
            # Extract hashtags
            words = post.content.split()
            for word in words:
                if word.startswith('#'):
                    interests['hashtags'].append(word.lower())
            
            # Track authors
            interests['authors'].append(post.author_id)
            
            # Track content type (has image, text length, etc.)
            if post.image:
                interests['content_types'].append('image')
            else:
                interests['content_types'].append('text')

        return interests

    @staticmethod
    def calculate_explore_score(post, user, user_interests):
        """
        Calculate score for explore page recommendation
        """
        # Content similarity score
        content_similarity = 0
        if user_interests['content_types']:
            post_type = 'image' if post.image else 'text'
            type_match = sum(
                1 for ct in user_interests['content_types'] if ct == post_type
            )
            content_similarity = type_match / len(user_interests['content_types'])

        # Engagement score (from InstagramMainFeedAlgorithm)
        engagement_score = InstagramMainFeedAlgorithm.calculate_engagement_score(post)

        # Freshness score
        recency_score = InstagramMainFeedAlgorithm.calculate_recency_score(post)

        # Diversity - posts from unfollowed accounts
        diversity_boost = 1.2  # Boost for new creators

        explore_score = (
            (engagement_score / 100) * 0.40 +
            content_similarity * 0.30 +
            recency_score * 0.20 +
            diversity_boost * 0.10
        )

        return explore_score

    @staticmethod
    def get_explore_feed(user, limit=20):
        """Get Instagram Explore page recommendations"""
        following_users = user.profile.following.values_list('user', flat=True)
        user_interests = InstagramExplorePageAlgorithm.extract_user_interests(user)

        # Get posts from unfollowed accounts
        explore_posts = Post.objects.exclude(
            Q(author__in=following_users) | Q(author=user)
        ).select_related(
            'author', 'author__profile'
        ).prefetch_related(
            'likes', 'comments'
        )[:500]  # Sample for performance

        # Score and rank
        scored_posts = [
            (post, InstagramExplorePageAlgorithm.calculate_explore_score(post, user, user_interests))
            for post in explore_posts
        ]

        scored_posts.sort(key=lambda x: x[1], reverse=True)
        return [post for post, _ in scored_posts[:limit]]


class InstagramReelsAlgorithm:
    """
    Instagram Reels Algorithm
    Optimized for short-form video with emphasis on watch completion and engagement
    """

    @staticmethod
    def calculate_video_completion_rate(post):
        """
        Calculate estimated video completion rate
        Based on: views count and engagement
        """
        from .extended_models import UserEngagement
        
        views = UserEngagement.objects.filter(
            post=post,
            engagement_type='view'
        ).count()

        engagement = post.likes.count() + post.comments.count()

        if views == 0:
            return 0.5
        
        completion_rate = engagement / views
        return min(completion_rate, 1.0)

    @staticmethod
    def calculate_watch_time_score(post):
        """
        Calculate average watch time for a reel
        Videos with high watch time are ranked higher
        """
        from .extended_models import UserEngagement
        
        views_data = UserEngagement.objects.filter(
            post=post,
            engagement_type='view'
        ).aggregate(
            avg_duration=Avg('duration_seconds'),
            total_views=Count('id')
        )

        avg_duration = views_data.get('avg_duration', 0) or 0
        total_views = views_data.get('total_views', 0)

        if total_views == 0:
            return 1.0

        # Normalize watch time (assuming 30-60 second reels)
        watch_time_score = min(avg_duration / 45, 2.0)  # 45 sec is optimal

        return watch_time_score

    @staticmethod
    def calculate_reels_score(post, user):
        """
        Calculate ranking score for Reels
        Heavy weight on: completion rate, watch time, engagement
        """
        engagement_score = InstagramMainFeedAlgorithm.calculate_engagement_score(post)
        completion_rate = InstagramReelsAlgorithm.calculate_video_completion_rate(post)
        watch_time_score = InstagramReelsAlgorithm.calculate_watch_time_score(post)
        recency_score = InstagramMainFeedAlgorithm.calculate_recency_score(post)

        reels_score = (
            (engagement_score / 100) * 0.25 +
            completion_rate * 0.35 +
            watch_time_score * 0.25 +
            recency_score * 0.15
        )

        return reels_score

    @staticmethod
    def get_reels_feed(user, limit=30):
        """Get Reels recommendations"""
        reels = Post.objects.filter(
            image__isnull=False  # Has video/media
        ).select_related(
            'author', 'author__profile'
        ).prefetch_related(
            'likes', 'comments'
        )

        scored_reels = [
            (post, InstagramReelsAlgorithm.calculate_reels_score(post, user))
            for post in reels
        ]

        scored_reels.sort(key=lambda x: x[1], reverse=True)
        return [post for post, _ in scored_reels[:limit]]


class InstagramStoriesAlgorithm:
    """
    Instagram Stories Algorithm
    Prioritizes: close friends, frequent interactions, recency
    """

    @staticmethod
    def get_stories_order(user):
        """
        Get ordered list of story creators to show
        Instagram shows close friends first, then others
        """
        user_profile = user.profile
        
        # Get close friends (highest priority)
        close_friends = user_profile.close_friends.all() \
            if hasattr(user_profile, 'close_friends') else []
        close_friend_ids = [cf.user_id for cf in close_friends]

        # Get users with active stories (posted in last 24h)
        following_users = user_profile.following.values_list('user_id', flat=True)
        
        users_with_stories = Post.objects.filter(
            author_id__in=following_users,
            created_at__gte=timezone.now() - timedelta(hours=24)
        ).values_list('author_id', flat=True).distinct()

        # Sort: close friends first, then by recency of story
        stories_order = []
        
        # Add close friends first
        for cf_id in close_friend_ids:
            if cf_id in users_with_stories:
                stories_order.append(cf_id)

        # Then add other users with stories
        for author_id in users_with_stories:
            if author_id not in stories_order:
                stories_order.append(author_id)

        return stories_order[:50]

    @staticmethod
    def get_stories_feed(user):
        """Get user's stories feed"""
        stories_order = InstagramStoriesAlgorithm.get_stories_order(user)
        
        users = User.objects.filter(id__in=stories_order)
        return users


class InstagramSearchAlgorithm:
    """
    Instagram Search & Discovery Algorithm
    Ranks results by relevance, popularity, and user interest
    """

    @staticmethod
    def search_posts(query, user, limit=20):
        """
        Search posts by content
        Ranks by: relevance (keyword match), engagement, recency
        """
        posts = Post.objects.filter(
            Q(content__icontains=query) |
            Q(author__username__icontains=query) |
            Q(author__first_name__icontains=query)
        ).select_related(
            'author', 'author__profile'
        ).prefetch_related(
            'likes', 'comments'
        )

        scored_posts = []
        for post in posts:
            # Relevance score (keyword matches)
            query_lower = query.lower()
            relevance_score = 0
            if query_lower in post.content.lower():
                relevance_score += 2.0
            if query_lower in post.author.username.lower():
                relevance_score += 1.5

            # Combine with engagement
            engagement = InstagramMainFeedAlgorithm.calculate_engagement_score(post)
            recency = InstagramMainFeedAlgorithm.calculate_recency_score(post)

            search_score = (
                relevance_score * 0.50 +
                (engagement / 100) * 0.35 +
                recency * 0.15
            )

            scored_posts.append((post, search_score))

        scored_posts.sort(key=lambda x: x[1], reverse=True)
        return [post for post, _ in scored_posts[:limit]]

    @staticmethod
    def search_users(query, user, limit=20):
        """Search for users"""
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query)
        ).select_related('profile').exclude(id=user.id)

        # Score by: follower count, mutual followers
        scored_users = []
        for search_user in users:
            follower_count = search_user.profile.followers.count()
            
            # Check mutual followers
            mutual = user.profile.following.filter(user=search_user).exists()
            
            score = (
                follower_count * 0.6 +
                (1.5 if mutual else 0.5) * 100
            )

            scored_users.append((search_user, score))

        scored_users.sort(key=lambda x: x[1], reverse=True)
        return [search_user for search_user, _ in scored_users[:limit]]


class InstagramHashtagAlgorithm:
    """
    Instagram Hashtag Feed Algorithm
    Shows relevant posts for a specific hashtag
    """

    @staticmethod
    def get_hashtag_feed(hashtag, user, limit=20):
        """
        Get posts for a specific hashtag
        Ranked by: engagement, recency, user relevance
        """
        posts = Post.objects.filter(
            content__icontains=f'#{hashtag}'
        ).select_related(
            'author', 'author__profile'
        ).prefetch_related(
            'likes', 'comments'
        )

        scored_posts = []
        for post in posts:
            engagement = InstagramMainFeedAlgorithm.calculate_engagement_score(post)
            recency = InstagramMainFeedAlgorithm.calculate_recency_score(post)
            
            # Boost if from followed account
            relationship = InstagramMainFeedAlgorithm.calculate_relationship_score(user, post.author)

            score = (
                (engagement / 100) * 0.40 +
                recency * 0.35 +
                relationship * 0.25
            )

            scored_posts.append((post, score))

        scored_posts.sort(key=lambda x: x[1], reverse=True)
        return [post for post, _ in scored_posts[:limit]]

    @staticmethod
    def get_trending_hashtags(limit=20):
        """
        Get trending hashtags
        Based on: frequency increase, engagement velocity
        """
        now = timezone.now()
        
        # Posts from last 24 hours
        recent_posts = Post.objects.filter(
            created_at__gte=now - timedelta(hours=24)
        ).values_list('content', flat=True)

        hashtag_stats = {}
        for content in recent_posts:
            words = content.split()
            for word in words:
                if word.startswith('#'):
                    hashtag = word.lower()
                    if hashtag not in hashtag_stats:
                        hashtag_stats[hashtag] = 0
                    hashtag_stats[hashtag] += 1

        # Sort by frequency
        trending = sorted(hashtag_stats.items(), key=lambda x: x[1], reverse=True)
        return [tag for tag, _ in trending[:limit]]


class InstagramRecommendationEngine:
    """
    Instagram's Main Recommendation Engine
    Combines all sub-algorithms for holistic recommendations
    """

    @staticmethod
    def get_unified_feed(user, algorithm_type='main', limit=20):
        """
        Get feed based on algorithm type
        """
        if algorithm_type == 'main':
            feed, total = InstagramMainFeedAlgorithm.get_feed(user, limit=limit)
        elif algorithm_type == 'explore':
            feed = InstagramExplorePageAlgorithm.get_explore_feed(user, limit=limit)
        elif algorithm_type == 'reels':
            feed = InstagramReelsAlgorithm.get_reels_feed(user, limit=limit)
        elif algorithm_type == 'stories':
            feed = InstagramStoriesAlgorithm.get_stories_feed(user)
        else:
            feed = []

        return feed

    @staticmethod
    def suggest_accounts(user, limit=10):
        """
        Suggest accounts to follow based on:
        - Followed by accounts user follows
        - Similar interests
        - Popular in user's region/network
        """
        following_users = user.profile.following.values_list('user', flat=True)
        
        # Find accounts followed by people user follows
        suggested = User.objects.filter(
            profile__followers__user__in=following_users
        ).exclude(
            Q(id=user.id) | Q(profile__followers__user=user)
        ).annotate(
            mutual_followers=Count('profile__followers__user')
        ).order_by('-mutual_followers')[:limit]

        return suggested
