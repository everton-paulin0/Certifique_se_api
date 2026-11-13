from rest_framework import serializers

class CourseCompletionSerializer(serializers.Serializer):
    tenant_id = serializers.CharField(max_length=100)
    student_name = serializers.CharField(max_length=255)
    student_document = serializers.CharField(max_length=50)
    student_signature = serializers.URLField(required=False, allow_null=True)
    
    instructor_name = serializers.CharField(max_length=255)
    instructor_document = serializers.CharField(max_length=50)
    instructor_signature = serializers.URLField(required=False, allow_null=True)
    
    course_name = serializers.CharField(max_length=255)
    duration_hours = serializers.IntegerField(min_value=1)
    start_date = serializers.DateField()
    end_date = serializers.DateField()