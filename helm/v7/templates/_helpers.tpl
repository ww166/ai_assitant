{{/*
v7 Helm chart 通用 helper 模板
定义可重用的命名标签
*/}}

{{- /*
v7.fullname: 生成完整资源名
*/}}
{{- define "v7.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- $name := default .Chart.Name .Values.nameOverride -}}
{{- if contains $name .Release.Name -}}
{{- .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{- /*
v7.chart: Chart 名 + 版本
*/}}
{{- define "v7.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- /*
v7.labels: 通用 Kubernetes 推荐标签
*/}}
{{- define "v7.labels" -}}
helm.sh/chart: {{ include "v7.chart" . }}
{{ include "v7.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/name: {{ include "v7.fullname" . }}
{{- end -}}

{{- /*
v7.selectorLabels: 用于 selector 的稳定标签
*/}}
{{- define "v7.selectorLabels" -}}
app.kubernetes.io/name: {{ include "v7.fullname" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

{{- /*
v7.serviceAccountName: ServiceAccount 名
*/}}
{{- define "v7.serviceAccountName" -}}
{{- if .Values.serviceAccount.create -}}
{{- default (include "v7.fullname" .) .Values.serviceAccount.name -}}
{{- else -}}
{{- default "default" .Values.serviceAccount.name -}}
{{- end -}}
{{- end -}}
