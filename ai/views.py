from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers

from ai.models import AIMessage, RAGKnowledge
from ai.serializers import AIMessageSerializer
from ai.services import RAGService
from common.permissions import RolePermission
from emergencies.models import Emergency


class AIMessageListCreateAPIView(generics.ListCreateAPIView):
    queryset = AIMessage.objects.select_related("emergency", "sender")
    serializer_class = AIMessageSerializer
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {"patient", "driver", "hospital_admin"}

    def perform_create(self, serializer):
        serializer.save(sender=self.request.user)


class AIAnalyzeAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, RolePermission]
    allowed_roles = {"patient", "driver", "hospital_admin"}

    @extend_schema(
        request=inline_serializer(
            name="AIAnalyzeRequest",
            fields={
                "emergency": serializers.UUIDField(required=False),
                "prompt": serializers.CharField(),
            },
        ),
        responses={201: OpenApiResponse(description="AI analysis response")},
    )
    def post(self, request):
        prompt = (request.data.get("prompt") or "").strip()
        emergency_id = request.data.get("emergency")
        if not prompt:
            return Response({"detail": "prompt is required."}, status=status.HTTP_400_BAD_REQUEST)

        emergency = None
        if emergency_id:
            emergency = generics.get_object_or_404(
                Emergency,
                id=emergency_id,
            )

        context_doc = RAGKnowledge.objects.filter(is_active=True).first()
        context_id = str(context_doc.id) if context_doc else None
        analysis = RAGService().generate_response(prompt=prompt, context_id=context_id)

        user_message = AIMessage.objects.create(
            emergency=emergency,
            sender=request.user,
            role=AIMessage.Role.USER,
            content=prompt,
        )
        assistant_message = AIMessage.objects.create(
            emergency=emergency,
            sender=request.user,
            role=AIMessage.Role.ASSISTANT,
            content=f"Assessment: {analysis['status']}",
        )

        return Response(
            {
                "analysis": analysis,
                "user_message": AIMessageSerializer(user_message).data,
                "assistant_message": AIMessageSerializer(assistant_message).data,
            },
            status=status.HTTP_201_CREATED,
        )
