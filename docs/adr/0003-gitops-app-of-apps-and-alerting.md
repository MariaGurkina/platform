# ADR 0003: App of Apps и алертинг через GitOps

- Статус: принято
- Дата: 2026-12-16

## Контекст

Мониторинг (`kube-prometheus-stack`) сначала был установлен вручную через `helm install`, затем перенесён в Argo CD. Приложения `nginx` и `inventory-api` тоже управляются Argo CD. Нужно было, чтобы конфигурация всех Application лежала в Git, а добавление правила алерта и его проверка шли тем же путём, что и изменения приложений.

## Решение

### App of Apps

Корневой Application `root-apps` смотрит на папку `cluster/argocd-apps/` в репозитории. Каждый файл в этой папке описывает один Application: `monitoring`, `nginx`, `inventory-api`. Корневой Application создаётся один раз вручную, остальные синхронизируются из Git.

Автоматическое удаление (`prune`) на корневом приложении выключено. Если бы оно было включено, удаление файла из `cluster/argocd-apps/` каскадно удалило бы приложения в кластере. Включать его стоит после того, как конфигурация полностью проверена.

### Алертинг

Правило `InventoryApiNoReplicas` лежит рядом с приложением, в `apps/inventory-api/alerts.yaml`, и синхронизируется Application `inventory-api`. Оно срабатывает, если метрика `kube_deployment_status_replicas_available` равна 0 дольше минуты. Метрика берётся из `kube-state-metrics`, поэтому не требует изменений в коде приложения.

Alertmanager включён в `cluster/argocd-apps/monitoring.yaml`. Пока без уведомлений: алерты видны в интерфейсах Prometheus и Alertmanager.

## Проверка

Проверка прошла через Git, а не через ручное масштабирование:

1. В `apps/inventory-api/deployment.yaml` поставлено `replicas: 0`, коммит и push.
2. После refresh Application `inventory-api` метрика `kube_deployment_status_replicas_available` стала 0.
3. Алерт `InventoryApiNoReplicas` перешёл в `Pending`, а через минуту в `Firing`.
4. В Git возвращено `replicas: 2`, после синхронизации метрика снова стала 2, алерт перешёл в `Inactive`.

Ручное `kubectl scale deployment inventory-api --replicas=0` не сработало: `selfHeal` вернул реплики раньше, чем алерт успел перейти в `Pending`. Это показывает, что ручные изменения в кластере откатываются, а источник правды — Git.

## Последствия

- Все изменения конфигурации мониторинга и приложений проходят через Git: коммит, push, синхронизация Argo CD.
- Секреты (пароль Grafana) хранятся в Kubernetes-секрете и в Git не попадают.
- Для уведомлений в Telegram понадобится отдельный секрет с токеном бота и получатель в Alertmanager. Это следующий шаг, он не выполнен.
- Ресурсы ограничены: на воркерах по 3 ГБ RAM, поэтому Prometheus и Alertmanager получили явные лимиты памяти.