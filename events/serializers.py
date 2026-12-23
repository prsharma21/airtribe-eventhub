from rest_framework import serializers

from .models import Event, Reservation


class EventSerializer(serializers.ModelSerializer):
    reservations_count = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'id',
            'title',
            'venue',
            'date',
            'total_seats',
            'available_seats',
            'status',
            'created_at',
            'reservations_count',
        ]

    def get_reservations_count(self, obj):
        return obj.reservations.filter(status='confirmed').count()

    def validate(self, data):
        total_seats = data.get(
            'total_seats',
            getattr(self.instance, 'total_seats', 0),
        )
        available_seats = data.get(
            'available_seats',
            getattr(self.instance, 'available_seats', 0),
        )
        if available_seats > total_seats:
            raise serializers.ValidationError('available_seats cannot exceed total_seats.')
        return data


class ReservationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reservation
        fields = [
            'id',
            'event',
            'attendee_name',
            'attendee_email',
            'seats_reserved',
            'status',
            'created_at',
        ]
        read_only_fields = ['status', 'created_at']

    def validate_seats_reserved(self, value):
        if value < 1:
            raise serializers.ValidationError('Must reserve at least 1 seat.')
        return value

    def validate(self, data):
        event = data.get('event', getattr(self.instance, 'event', None))
        if event is None:
            return data

        if event.status not in ('upcoming', 'ongoing'):
            raise serializers.ValidationError(
                f'Cannot reserve seats for a {event.status} event.'
            )

        seats_reserved = data.get(
            'seats_reserved',
            getattr(self.instance, 'seats_reserved', 0),
        )
        available_seats = event.available_seats

        # Confirmed reservations already hold seats on their current event.
        if (
            self.instance
            and self.instance.status == 'confirmed'
            and self.instance.event_id == event.id
        ):
            available_seats += self.instance.seats_reserved

        if self.instance and self.instance.status == 'cancelled':
            return data

        if seats_reserved > available_seats:
            raise serializers.ValidationError(
                f'Only {available_seats} seat(s) available.'
            )
        return data

    def create(self, validated_data):
        event = validated_data['event']
        event.available_seats -= validated_data['seats_reserved']
        event.save()
        return Reservation.objects.create(**validated_data)

    def update(self, instance, validated_data):
        new_event = validated_data.get('event', instance.event)
        new_seats = validated_data.get('seats_reserved', instance.seats_reserved)

        if instance.status == 'confirmed':
            if new_event.id != instance.event_id:
                instance.event.available_seats += instance.seats_reserved
                instance.event.save()
                new_event.available_seats -= new_seats
                new_event.save()
            elif new_seats != instance.seats_reserved:
                instance.event.available_seats += instance.seats_reserved - new_seats
                instance.event.save()

        return super().update(instance, validated_data)
