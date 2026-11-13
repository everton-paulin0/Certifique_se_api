from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .serializers import CourseCompletionSerializer
from use_cases.register_completion import RegisterCourseCompletionUseCase
from infrastructure.repositories import DjangoCourseCompletionRepository

class CourseCompletionAPIView(APIView):
    def post(self, request):
        serializer = CourseCompletionSerializer(data=request.data)
        
        if serializer.is_valid():
            try:
                # Instancia as camadas de infraestrutura e caso de uso
                repository = DjangoCourseCompletionRepository()
                use_case = RegisterCourseCompletionUseCase(repository)
                
                # Executa a regra de negócio com os dados validados
                use_case.execute(serializer.validated_data)
                
                return Response(
                    {"message": "Conclusão de curso cadastrada e persistida com sucesso!"},
                    status=status.HTTP_201_CREATED
                )
            except Exception as e:
                return Response(
                    {"error": str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
                
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)