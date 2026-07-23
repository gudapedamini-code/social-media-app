"""
Extended Django Models to support all algorithms
Add UserEngagement and other tracking models
"""

from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserEngagement(models.Model):
    """
    Track all user interactions for algorithm optimization
    """
    ENGAGEMENT_TYPES = [
        ('like', 'Like'),
        ('comment', 'Comment'),
        ('save', 'Save'),
        ('share', 'Share'),
        ('view', 'View'),
        ('snap_sent', 'Snap Sent'),
        ('snap_received', 'Snap Received'),
        ('chat', 'Chat'),
        ('follow', 'Follow'),
        ('mention', 'Mention'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='userengagement_set')
    post = models.ForeignKey('Post', on_delete=models.CASCADE, null=True, blank=True, related_name='engagements')
    target_user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='received_engagements')
    engagement_type = models.CharField(max_length=20, choices=ENGAGEMENT_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Engagement metadata
    duration_seconds = models.IntegerField(null=True, blank=True)  # For views/watch time
    device_type = models.CharField(max_length=20, null=True, blank=True)  # Mobile, Desktop, Tablet

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'engagement_type']),
            models.Index(fields=['post', '-created_at']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.engagement_type} on {self.post}"


class UserPreferences(models.Model):
    """
    Store user preferences for algorithm optimization
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences')
    
    # Feed preferences
    feed_type = models.CharField(
        max_length=20,
        choices=[('chronological', 'Chronological'), ('ranked', 'Ranked'), ('hybrid', 'Hybrid')],
        default='ranked'
    )
    algorithm_preference = models.CharField(
        max_length=50,
        choices=[('instagram', 'Instagram'), ('snapchat', 'Snapchat'), ('hybrid', 'Hybrid')],
        default='hybrid'
    )
    
    # Notification preferences
    enable_notifications = models.BooleanField(default=True)
    notify_likes = models.BooleanField(default=True)
    notify_comments = models.BooleanField(default=True)
    notify_follows = models.BooleanField(default=True)
    notify_mentions = models.BooleanField(default=True)
    notify_messages = models.BooleanField(default=True)
    
    # Quiet hours (24-hour format)
    quiet_hours_enabled = models.BooleanField(default=False)
    quiet_hours_start = models.IntegerField(default=23)  # 11 PM
    quiet_hours_end = models.IntegerField(default=8)    # 8 AM
    
    # Privacy preferences
    private_account = models.BooleanField(default=False)
    allow_messages_from_non_followers = models.BooleanField(default=True)
    show_activity_status = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preferences for {self.user.username}"


class UserBlock(models.Model):
    """
    Track blocked users for feed filtering
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocking')
    blocked_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blocked_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'blocked_user')

    def __str__(self):
        return f"{self.user.username} blocked {self.blocked_user.username}"


class UserMute(models.Model):
    """
    Mute notifications from specific users
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='muting')
    muted_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='muted_by')
    mute_posts = models.BooleanField(default=True)
    mute_notifications = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'muted_user')

    def __str__(self):
        return f"{self.user.username} muted {self.muted_user.username}"


class CloseFriends(models.Model):
    """
    Instagram-style close friends list for prioritization
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='close_friends_list')
    friends = models.ManyToManyField(User, related_name='in_close_friends_of', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Close Friends of {self.user.username}"


class PostMetadata(models.Model):
    """
    Store additional metadata for posts needed by algorithms
    """
    post = models.OneToOneField('Post', on_delete=models.CASCADE, related_name='metadata')
    
    # Engagement metrics
    views_count = models.IntegerField(default=0)
    shares_count = models.IntegerField(default=0)
    saves_count = models.IntegerField(default=0)
    watch_time_total = models.IntegerField(default=0)  # seconds
    
    # Algorithm metrics
    is_viral = models.BooleanField(default=False)
    is_trending = models.BooleanField(default=False)
    quality_score = models.FloatField(default=0.5)  # 0-1
    
    # Content analysis
    hashtag_count = models.IntegerField(default=0)
    mention_count = models.IntegerField(default=0)
    has_link = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Metadata for Post {self.post.id}"


class AlgorithmExperiment(models.Model):
    """
    Track A/B testing and algorithm experiments
    """
    ALGORITHM_CHOICES = [
        ('instagram', 'Instagram'),
        ('snapchat', 'Snapchat'),
        ('hybrid', 'Hybrid'),
        ('collaborative_filtering', 'Collaborative Filtering'),
        ('content_based', 'Content-Based'),
        ('trending', 'Trending'),
    ]

    name = models.CharField(max_length=255)
    algorithm = models.CharField(max_length=50, choices=ALGORITHM_CHOICES)
    description = models.TextField(blank=True)
    
    # Experiment parameters
    is_active = models.BooleanField(default=False)
    percentage = models.IntegerField(default=50)  # % of users in this experiment
    
    # Metrics
    engagement_lift = models.FloatField(default=0.0)  # Percentage improvement
    retention_lift = models.FloatField(default=0.0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class FeedCache(models.Model):
    """
    Cache computed feeds for performance
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feed_caches')
    feed_type = models.CharField(
        max_length=50,
        choices=[
            ('instagram', 'Instagram Feed'),
            ('discover', 'Discover'),
            ('trending', 'Trending'),
            ('explore', 'Explore'),
            ('snapchat_friends', 'Snapchat Friends'),
        ]
    )
    
    # Cached post IDs as JSON
    cached_post_ids = models.JSONField(default=list)
    
    # Cache validity
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'feed_type')

    def __str__(self):
        return f"Feed Cache for {self.user.username} - {self.feed_type}"


class UserInteractionPattern(models.Model):
    """
    Analyze user interaction patterns for personalization
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='interaction_pattern')
    
    # Interaction times
    most_active_hour = models.IntegerField(null=True)  # 0-23
    most_active_day = models.IntegerField(null=True)   # 0-6 (Mon-Sun)
    
    # Content preferences
    prefers_images = models.BooleanField(default=False)
    prefers_text = models.BooleanField(default=False)
    avg_post_read_time = models.IntegerField(default=0)  # seconds
    
    # Engagement behavior
    avg_likes_per_day = models.FloatField(default=0.0)
    avg_comments_per_day = models.FloatField(default=0.0)
    avg_shares_per_day = models.FloatField(default=0.0)
    
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Interaction Pattern for {self.user.username}"


# Signal handlers for creating related objects

@receiver(post_save, sender=User)
def create_user_preferences(sender, instance, created, **kwargs):
    """Create UserPreferences when a new user is created"""
    if created:
        UserPreferences.objects.create(user=instance)
        CloseFriends.objects.create(user=instance)
        UserInteractionPattern.objects.create(user=instance)


@receiver(post_save, sender='social.Post')
def create_post_metadata(sender, instance, created, **kwargs):
    """Create PostMetadata when a new post is created"""
    if created:
        PostMetadata.objects.create(post=instance)
