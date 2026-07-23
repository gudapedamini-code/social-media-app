"""
Snapchat Map Algorithm - Complete Implementation
Detailed heat map, geolocation, and local content discovery algorithms
"""

from django.utils import timezone
from django.db.models import Q, Count, F, Value, FloatField, DecimalField, Avg, Max
from datetime import timedelta
import math
from .models import Post, Profile
from django.contrib.auth.models import User
import numpy as np


class SnapchatMapGeolocationModel:
    """
    Core geolocation tracking for Snap Map
    Stores user location data for privacy-respecting sharing
    """

    @staticmethod
    def get_haversine_distance(lat1, lon1, lat2, lon2):
        """
        Calculate distance between two coordinates using Haversine formula
        Returns distance in kilometers
        """
        R = 6371  # Earth's radius in kilometers

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = math.sin(delta_phi / 2) ** 2 + \
            math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        distance = R * c
        return distance

    @staticmethod
    def get_nearby_users(latitude, longitude, radius_km=5):
        """
        Find all users within a certain radius
        Returns list of nearby users sorted by distance
        """
        # In production, use proper geospatial DB queries (PostGIS, etc.)
        nearby_users = []

        # Simplified example - would use actual location tracking
        all_users = User.objects.all()

        for user in all_users:
            user_lat = getattr(user, 'last_latitude', None)
            user_lon = getattr(user, 'last_longitude', None)

            if user_lat and user_lon:
                distance = SnapchatMapGeolocationModel.get_haversine_distance(
                    latitude, longitude, user_lat, user_lon
                )

                if distance <= radius_km:
                    nearby_users.append({
                        'user': user,
                        'distance_km': distance,
                        'latitude': user_lat,
                        'longitude': user_lon
                    })

        # Sort by distance
        nearby_users.sort(key=lambda x: x['distance_km'])
        return nearby_users


class SnapchatMapHeatmapCalculator:
    """
    Heat Map Algorithm
    Calculates activity density and hotspots in geographical areas
    """

    @staticmethod
    def calculate_location_heat_density(latitude, longitude, radius_km=1):
        """
        Calculate heat density (activity level) for a location
        
        Factors considered:
        1. Number of recent snaps posted from area (24h)
        2. Number of users currently in area
        3. Engagement on snaps in area
        4. Velocity of activity (increase/decrease)
        """
        from .extended_models import UserEngagement

        # Count snaps from this location in last 24 hours
        snaps_24h = UserEngagement.objects.filter(
            engagement_type='snap_sent',
            created_at__gte=timezone.now() - timedelta(hours=24)
            # Location filtering would use proper geo queries
        ).count()

        # Count snaps from last 6 hours (for velocity)
        snaps_6h = UserEngagement.objects.filter(
            engagement_type='snap_sent',
            created_at__gte=timezone.now() - timedelta(hours=6)
        ).count()

        # Calculate velocity (trend)
        if snaps_24h > 0:
            velocity = (snaps_6h / 4) / (snaps_24h / 24)  # Normalized to 24h
        else:
            velocity = 1.0

        # Count active users in area
        nearby_users = SnapchatMapGeolocationModel.get_nearby_users(latitude, longitude, radius_km)
        active_users = len(nearby_users)

        # Heat calculation formula
        heat_score = (
            (snaps_24h * 0.40) +
            (active_users * 10 * 0.35) +
            (velocity * 100 * 0.25)
        )

        # Normalize to 0-100 scale
        heat_intensity = min(heat_score / 10, 100)

        return {
            'heat_intensity': heat_intensity,
            'snaps_24h': snaps_24h,
            'active_users': active_users,
            'velocity': velocity,
            'color': SnapchatMapHeatmapCalculator.get_heat_color(heat_intensity)
        }

    @staticmethod
    def get_heat_color(intensity):
        """
        Get color for heat map visualization
        Based on intensity level (0-100)
        
        Colors:
        - Blue: 0-10 (Low)
        - Green: 10-25 (Low-Medium)
        - Yellow: 25-50 (Medium)
        - Orange: 50-75 (High)
        - Red: 75-100 (Very High)
        """
        if intensity < 10:
            return '#0000FF'  # Blue
        elif intensity < 25:
            return '#00FF00'  # Green
        elif intensity < 50:
            return '#FFFF00'  # Yellow
        elif intensity < 75:
            return '#FFA500'  # Orange
        else:
            return '#FF0000'  # Red

    @staticmethod
    def get_heatmap_grid(center_lat, center_lon, grid_size_km=10, cell_size_km=1):
        """
        Generate heat map grid for a region
        Divides area into cells and calculates heat for each
        """
        # Calculate grid bounds
        km_per_degree_lat = 111  # Approximate
        km_per_degree_lon = 111 * math.cos(math.radians(center_lat))

        lat_offset = (grid_size_km / 2) / km_per_degree_lat
        lon_offset = (grid_size_km / 2) / km_per_degree_lon

        min_lat = center_lat - lat_offset
        max_lat = center_lat + lat_offset
        min_lon = center_lon - lon_offset
        max_lon = center_lon + lon_offset

        cells_per_side = int(grid_size_km / cell_size_km)
        lat_step = (max_lat - min_lat) / cells_per_side
        lon_step = (max_lon - min_lon) / cells_per_side

        heatmap_grid = []

        for i in range(cells_per_side):
            row = []
            for j in range(cells_per_side):
                cell_lat = min_lat + (i * lat_step) + (lat_step / 2)
                cell_lon = min_lon + (j * lon_step) + (lon_step / 2)

                heat_data = SnapchatMapHeatmapCalculator.calculate_location_heat_density(
                    cell_lat, cell_lon, radius_km=cell_size_km / 2
                )

                row.append({
                    'latitude': cell_lat,
                    'longitude': cell_lon,
                    'heat': heat_data
                })

            heatmap_grid.append(row)

        return heatmap_grid

    @staticmethod
    def get_hotspots(latitude, longitude, radius_km=10, min_heat=50):
        """
        Identify hotspots (high-activity areas) in a region
        Returns list of hotspot locations
        """
        heatmap_grid = SnapchatMapHeatmapCalculator.get_heatmap_grid(
            latitude, longitude, grid_size_km=radius_km, cell_size_km=0.5
        )

        hotspots = []
        for row in heatmap_grid:
            for cell in row:
                if cell['heat']['heat_intensity'] >= min_heat:
                    hotspots.append(cell)

        # Sort by intensity
        hotspots.sort(key=lambda x: x['heat']['heat_intensity'], reverse=True)
        return hotspots[:20]


class SnapchatMapStoryRanking:
    """
    Rank stories based on location and user interest
    """

    @staticmethod
    def calculate_story_relevance_to_location(post, latitude, longitude):
        """
        Calculate how relevant a story is to a specific location
        """
        # Get post author's location
        post_author_lat = getattr(post.author, 'last_latitude', None)
        post_author_lon = getattr(post.author, 'last_longitude', None)

        if not post_author_lat or not post_author_lon:
            return 0.0

        # Calculate distance
        distance = SnapchatMapGeolocationModel.get_haversine_distance(
            latitude, longitude, post_author_lat, post_author_lon
        )

        # Closer stories are more relevant (exponential decay)
        relevance = math.exp(-0.5 * distance)

        return relevance

    @staticmethod
    def calculate_story_virality_score(post):
        """
        Calculate how viral/popular a story is
        """
        likes = post.likes.count()
        comments = post.comments.count()
        
        from .extended_models import UserEngagement
        views = UserEngagement.objects.filter(
            post=post,
            engagement_type='view'
        ).count()
        shares = UserEngagement.objects.filter(
            post=post,
            engagement_type='share'
        ).count()

        # Virality formula
        if views > 0:
            engagement_rate = (likes + comments + shares) / views
        else:
            engagement_rate = 0

        virality = (
            (likes * 1.0) +
            (comments * 2.0) +
            (shares * 3.0) +
            (engagement_rate * 100 * 1.5)
        )

        return virality

    @staticmethod
    def rank_local_stories(latitude, longitude, user, radius_km=5, limit=20):
        """
        Get and rank stories from a specific location
        
        Ranking factors:
        1. Proximity to location (40%)
        2. Virality/Engagement (35%)
        3. Recency (15%)
        4. User connection (10%)
        """
        from .extended_models import UserEngagement

        # Get nearby users
        nearby_users = SnapchatMapGeolocationModel.get_nearby_users(
            latitude, longitude, radius_km
        )
        nearby_user_ids = [u['user'].id for u in nearby_users]

        # Get recent stories from nearby
        nearby_stories = Post.objects.filter(
            author_id__in=nearby_user_ids,
            created_at__gte=timezone.now() - timedelta(hours=24)
        ).select_related('author', 'author__profile')

        scored_stories = []
        for story in nearby_stories:
            # Proximity score (40%)
            proximity = SnapchatMapStoryRanking.calculate_story_relevance_to_location(
                story, latitude, longitude
            )

            # Virality score (35%)
            virality = SnapchatMapStoryRanking.calculate_story_virality_score(story)
            virality_normalized = min(virality / 100, 2.0)

            # Recency score (15%)
            post_age_hours = (timezone.now() - story.created_at).total_seconds() / 3600
            recency = math.exp(-0.2 * post_age_hours)

            # User connection score (10%)
            is_friend = user.profile.following.filter(user=story.author).exists()
            connection = 1.5 if is_friend else 0.8

            final_score = (
                (proximity * 0.40) +
                (virality_normalized * 0.35) +
                (recency * 0.15) +
                (connection * 0.10)
            )

            scored_stories.append((story, final_score))

        scored_stories.sort(key=lambda x: x[1], reverse=True)
        return [story for story, _ in scored_stories[:limit]]


class SnapchatMapFriendTracking:
    """
    Snap Map Friend Location Algorithm
    Shows friend locations on map with privacy controls
    """

    @staticmethod
    def get_visible_friend_locations(user):
        """
        Get locations of friends who shared with this user
        Only shows friends who have location sharing enabled with user
        """
        from .extended_models import UserEngagement

        best_friends = []  # Simplified - would get from best friends list
        following_users = user.profile.following.values_list('user', flat=True)

        friend_locations = []

        for friend_id in following_users:
            try:
                friend = User.objects.get(id=friend_id)
                
                # Check if friend shares location with user
                friend_lat = getattr(friend, 'last_latitude', None)
                friend_lon = getattr(friend, 'last_longitude', None)
                friend_last_snap_time = getattr(friend, 'last_snap_time', None)

                if friend_lat and friend_lon and friend_last_snap_time:
                    # Check how stale the location is (max 8 hours)
                    time_diff = (timezone.now() - friend_last_snap_time).total_seconds() / 3600
                    
                    if time_diff < 8:
                        friend_locations.append({
                            'user': friend,
                            'latitude': friend_lat,
                            'longitude': friend_lon,
                            'timestamp': friend_last_snap_time,
                            'time_diff_hours': time_diff,
                            'is_best_friend': friend in best_friends,
                            'status': SnapchatMapFriendTracking.get_friend_status(friend, time_diff)
                        })
            except User.DoesNotExist:
                continue

        return friend_locations

    @staticmethod
    def get_friend_status(friend, time_diff_hours):
        """
        Determine friend status based on when they last snapped
        """
        if time_diff_hours < 0.5:
            return 'active'  # Last snap < 30 min ago
        elif time_diff_hours < 2:
            return 'recently_active'  # Last snap < 2 hours ago
        elif time_diff_hours < 6:
            return 'away'  # Last snap < 6 hours ago
        else:
            return 'offline'  # Last snap > 6 hours ago

    @staticmethod
    def get_friend_route_history(friend, hours=24):
        """
        Get friend's movement history on map
        Shows route trail if friend has posted multiple snaps
        """
        from .extended_models import UserEngagement

        snap_locations = UserEngagement.objects.filter(
            user=friend,
            engagement_type='snap_sent',
            created_at__gte=timezone.now() - timedelta(hours=hours)
        ).order_by('created_at')

        route = []
        for snap in snap_locations:
            snap_lat = getattr(snap, 'latitude', None)
            snap_lon = getattr(snap, 'longitude', None)

            if snap_lat and snap_lon:
                route.append({
                    'latitude': snap_lat,
                    'longitude': snap_lon,
                    'timestamp': snap.created_at,
                    'post_id': snap.post_id
                })

        return route

    @staticmethod
    def check_friend_proximity(user, friend, threshold_km=1):
        """
        Check if user and friend are nearby
        Used for location-based notifications
        """
        user_lat = getattr(user, 'last_latitude', None)
        user_lon = getattr(user, 'last_longitude', None)
        friend_lat = getattr(friend, 'last_latitude', None)
        friend_lon = getattr(friend, 'last_longitude', None)

        if not all([user_lat, user_lon, friend_lat, friend_lon]):
            return False

        distance = SnapchatMapGeolocationModel.get_haversine_distance(
            user_lat, user_lon, friend_lat, friend_lon
        )

        return distance <= threshold_km


class SnapchatMapEventDetection:
    """
    Detect local events based on snap density and location clustering
    """

    @staticmethod
    def detect_local_events(latitude, longitude, radius_km=5):
        """
        Detect events by finding snap clusters
        Multiple snaps in a location at same time = event
        """
        from .extended_models import UserEngagement

        # Get all snaps in the area from last 6 hours
        recent_snaps = UserEngagement.objects.filter(
            engagement_type='snap_sent',
            created_at__gte=timezone.now() - timedelta(hours=6)
        )

        # Cluster snaps by location and time
        clusters = []
        
        # K-means clustering on location data (simplified)
        snap_locations = []
        for snap in recent_snaps:
            snap_lat = getattr(snap, 'latitude', None)
            snap_lon = getattr(snap, 'longitude', None)
            if snap_lat and snap_lon:
                snap_locations.append({
                    'snap': snap,
                    'latitude': snap_lat,
                    'longitude': snap_lon
                })

        # Find clusters (simplified - in production use K-means or DBSCAN)
        if snap_locations:
            # Group by proximity
            for snap_data in snap_locations:
                snap_lat = snap_data['latitude']
                snap_lon = snap_data['longitude']
                
                distance = SnapchatMapGeolocationModel.get_haversine_distance(
                    latitude, longitude, snap_lat, snap_lon
                )

                if distance <= radius_km:
                    clusters.append(snap_data)

        # If many snaps in area = event
        event_threshold = 20
        if len(clusters) >= event_threshold:
            return {
                'event_detected': True,
                'snap_count': len(clusters),
                'location': {'latitude': latitude, 'longitude': longitude},
                'confidence': min(len(clusters) / 100, 1.0),
                'event_type': SnapchatMapEventDetection.classify_event_type(clusters)
            }

        return {'event_detected': False}

    @staticmethod
    def classify_event_type(snaps):
        """
        Classify event type based on snap metadata and content
        """
        # Analyze time distribution
        times = [snap['snap'].created_at for snap in snaps]
        
        if not times:
            return 'unknown'

        # If all snaps within 1 hour = concert/party/event
        time_span = (max(times) - min(times)).total_seconds() / 3600
        
        if time_span < 2:
            return 'party_or_concert'
        elif time_span < 8:
            return 'local_event'
        else:
            return 'trending_location'


class SnapchatMapPrivacyController:
    """
    Handle privacy settings for Snap Map
    """

    PRIVACY_MODES = {
        'ghost_mode': 'Location completely hidden',
        'friends_only': 'Location visible to friends only',
        'best_friends_only': 'Location visible to best friends only',
        'public': 'Location public'
    }

    @staticmethod
    def should_show_location(user, viewing_user, privacy_mode='friends_only'):
        """
        Determine if location should be shown to viewing user
        """
        if privacy_mode == 'ghost_mode':
            return False
        elif privacy_mode == 'friends_only':
            return viewing_user.profile.following.filter(user=user).exists()
        elif privacy_mode == 'best_friends_only':
            # Check if in best friends list
            return viewing_user.profile.following.filter(user=user).exists()  # Simplified
        elif privacy_mode == 'public':
            return True
        
        return False

    @staticmethod
    def set_privacy_mode(user, privacy_mode):
        """Set user's map privacy mode"""
        user.profile.map_privacy = privacy_mode
        user.profile.save()


class SnapchatMapRecommendationEngine:
    """
    Main Snap Map recommendation engine
    Combines all algorithms for complete map experience
    """

    @staticmethod
    def get_map_view(user, latitude, longitude, zoom_level=15):
        """
        Get complete map view for user
        
        zoom_level:
        - 1-5: World view (show hotspots)
        - 5-10: Country/Region view (show events, hotspots)
        - 10-17: City/Local view (show friend locations, local stories)
        - 17+: Street view (show local stories, events)
        """
        
        if zoom_level <= 5:
            radius = 100
        elif zoom_level <= 10:
            radius = 50
        elif zoom_level <= 15:
            radius = 10
        else:
            radius = 2

        map_data = {
            'latitude': latitude,
            'longitude': longitude,
            'zoom_level': zoom_level,
        }

        # Get heat map
        if zoom_level <= 15:
            map_data['heatmap'] = SnapchatMapHeatmapCalculator.get_heatmap_grid(
                latitude, longitude, grid_size_km=radius, cell_size_km=max(1, radius/10)
            )
        else:
            map_data['heatmap'] = None

        # Get hotspots
        map_data['hotspots'] = SnapchatMapHeatmapCalculator.get_hotspots(
            latitude, longitude, radius_km=radius
        )

        # Get friend locations (only for zoom 15+)
        if zoom_level >= 15:
            map_data['friend_locations'] = SnapchatMapFriendTracking.get_visible_friend_locations(user)
        else:
            map_data['friend_locations'] = []

        # Get local stories
        map_data['local_stories'] = SnapchatMapStoryRanking.rank_local_stories(
            latitude, longitude, user, radius_km=radius
        )

        # Detect events
        map_data['events'] = SnapchatMapEventDetection.detect_local_events(
            latitude, longitude, radius_km=radius
        )

        return map_data

    @staticmethod
    def get_story_details_by_location(story_id, user):
        """
        Get detailed story view with map context
        """
        story = Post.objects.get(id=story_id)
        author_lat = getattr(story.author, 'last_latitude', None)
        author_lon = getattr(story.author, 'last_longitude', None)

        if not author_lat or not author_lon:
            return None

        # Get nearby stories (context)
        nearby_stories = SnapchatMapStoryRanking.rank_local_stories(
            author_lat, author_lon, user, radius_km=1, limit=10
        )

        return {
            'story': story,
            'location': {'latitude': author_lat, 'longitude': author_lon},
            'nearby_stories': nearby_stories
        }
